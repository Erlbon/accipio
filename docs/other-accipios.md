# Send downloads to another PC

Accipio on one PC can send its downloads to Accipio on another PC. One PC **sends**: you click there. The other PC **collects**: it downloads the files and keeps them.

This part is new. We have not yet tested it between two real PCs.

## Connect the two PCs

You do the first part on the PC that collects.

> [!WARNING]
> Pair only with your own PCs or with a person you trust. A paired Accipio can make this PC download any link. Do not tick an address of a public network. To end it, select the PC under **Paired Accipios** and click **Forget**, or clear the **Accept** box.

**On the PC that collects:**

1. Open **Tools > Other Accipios…**.
2. Choose **collects for others**.
3. Tick the address that the other PC can reach. Accipio listens only on the addresses that you tick.
4. Tick **Accept downloads from the Accipios paired below**.
5. Select the address, and click **Copy Address and Port**.
6. Click **Show a pairing code**. The code works once, for five minutes.

**On the PC that sends:**

1. Open **Tools > Other Accipios…**.
2. Choose **sends to another Accipio**.
3. Paste the address and the code, and click **Pair**.
4. Open **Tools > Rules**. On the **1 · Places** tab, make a place of the kind **Another Accipio**.
5. On the **4 · Rules** tab, choose this place in a rule.

If the PCs do not find each other, check that the firewall on the collecting PC allows Accipio. The port is 47610, unless you changed it.

## What happens to a download

- The rules of the collecting PC choose the folder there.
- The list on the sending PC shows **Waiting for**, **Sent to** or **Finished on**, with the name of the place. If the download fails, it shows **Failed**, and **Why Here?** shows the reason.
- If the other PC is off, the download waits. In the place, you can choose **Download here instead**.
- Magnet links and `.torrent` files always wait for the other PC.

> [!WARNING]
> Do not remove an unfinished download on the sending PC if you want to keep it on the other one. **Remove from List** also stops it on the other PC, and deletes the unfinished part there. A file that is finished there stays.

## Cookies and safety

**Send the site's cookies along** is on when you make the place. The other PC needs the cookies for downloads behind a login. Cookies can let someone use your login, so switch this off for a PC that is not yours.

Accipio encrypts everything that it sends between the two PCs. It keeps the key in Windows' Credential Manager. It refuses an Accipio that is not paired.
