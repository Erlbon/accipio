"""Code review of 2026-11-28: hardening of the link between Accipios and of the browser pipe (cards 147-150).

Real encrypted connections on 127.0.0.1, tmp_path, a stand-in key store (never the real keyring)."""
import os
import threading

import pytest

from accipio.core import ipc, link
from tests.test_link import MemoryKeys, collector, never_the_real_keyring, paired, sender  # noqa: F401  (fixtures)

needs_psk = pytest.mark.skipif(not link.available(), reason="this Python's ssl module has no pre-shared keys")


@needs_psk
def test_147_strangers_cannot_use_up_the_code_for_the_real_sender(collector, sender):
    node, listener, port, seen = collector
    code = node.begin_pairing()
    for _ in range(link.PAIRING_TRIES + 2):              # a script elsewhere on the network
        node._try_pairing("192.0.2.66")
    assert node._try_pairing("192.0.2.66") is None
    assert node.pairing_left() > 0
    assert link.pair(sender, "127.0.0.1", port, code).id == node.id


@needs_psk
def test_148_a_forgotten_sender_loses_the_line_it_holds_open(paired):
    sender, peer, node, seen = paired
    with link.Line(sender, peer) as line:
        assert line.ask(link.add("https://example.test/1"))["ok"]
        node.forget(sender.id)
        with pytest.raises(link.LinkError):
            line.ask(link.add("https://example.test/2"))
    assert [m["url"] for m, _ in seen] == ["https://example.test/1"]


@needs_psk
def test_149_a_pairing_never_replaces_an_accipio_paired_already(collector, sender, tmp_path):
    node, listener, port, seen = collector
    link.pair(sender, "127.0.0.1", port, node.begin_pairing())
    impostor = link.Node(str(tmp_path / "impostor"), MemoryKeys())
    impostor._state["id"] = sender.id                     # claims the paired sender's id
    with pytest.raises(link.WrongCode, match="paired with an Accipio of that id already"):
        link.pair(impostor, "127.0.0.1", port, node.begin_pairing())
    assert node.key_of(sender.id) and [p.id for p in node.peers()] == [sender.id]


@needs_psk
def test_149_a_collector_cannot_take_over_another_collectors_address(collector, sender, tmp_path):
    node, listener, port, seen = collector
    link.pair(sender, "127.0.0.1", port, node.begin_pairing())
    other = link.Node(str(tmp_path / "other"), MemoryKeys())
    other._state["id"] = node.id                          # a second machine claiming the first collector's id
    other_listener = link.Listener(other, lambda m, p: {"ok": True}, ["127.0.0.1"], port=0).start()
    try:
        other_port = other_listener.bound[0][1]
        with pytest.raises(link.Refused, match="Forget"):
            link.pair(sender, "127.0.0.1", other_port, other.begin_pairing())
    finally:
        other_listener.stop()
    assert sender.peer(node.id).port == port


def test_150_two_first_starts_at_once_end_with_one_key(tmp_path):
    folder = str(tmp_path / "config")
    keys, start = [], threading.Barrier(8)

    def first_start():
        start.wait()
        keys.append(ipc.key(folder))
    threads = [threading.Thread(target=first_start) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)
    with open(os.path.join(folder, "ipc.key"), "rb") as f:
        on_disk = f.read()
    assert len(keys) == 8 and set(keys) == {on_disk}
    assert [n for n in os.listdir(folder) if n.endswith(".tmp")] == []
    if os.name != "nt":
        assert os.stat(os.path.join(folder, "ipc.key")).st_mode & 0o077 == 0
