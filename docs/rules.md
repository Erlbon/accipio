# Rules

Rules choose the folder for each download. Open them with **Tools > Rules** (**Ctrl+Shift+R**).

The window has five tabs. Fill them in from left to right. Nothing is saved until you press **OK**, and the rules then count for new downloads only.

## 1 · Places

A place is a folder with a name. Rules use the name. If you give a place another folder, every rule that uses it follows.

- **Default** is the first place. Every download goes there, unless a rule chooses another place. At first it is your Downloads folder.
- Write a folder under Default as `%default%\Comics`.
- Write any other folder as a full path, such as `D:\Comics\{yyyy}-{MM}`.
- A place can also be [Accipio on another PC](other-accipios.md).

Accipio makes missing folders. In a folder you can use these pieces, which Accipio fills in for each download:

| Piece | What it becomes |
| --- | --- |
| `{yyyy}` `{MM}` `{dd}` | the year, month and day |
| `{week}` `{weekday}` | the number of the week, and the day of the week |
| `{domain}` | the site that the file comes from |
| `{pagedomain}` | the site of the page that you clicked on |
| `{channel}` `{uploader}` `{playlist}` `{title}` | details of a video |
| `{name}` `{ext}` | the name of the file, and its type |

## 2 · File Groups

A file group says what a download is. Give it file types, such as `cbz, cbr`, or names, such as `*invoice*`. A file is in the group when one of them fits.

Accipio comes with groups such as Video, Audio, Comics and Archives. You can change them.

> [!WARNING]
> Use **Reset to built-in…** only if you do not need your changes to these groups. It puts the built-in groups back as they were at first. Your own groups stay. To get your changes back, press **Cancel** in the Rules window.

## 3 · Site Groups

A site group says where a download comes from. You do not need one to make a rule.

A site fits the page that you clicked on, or the address of the file. This matters when a blog links to files on other sites. A link that you paste has no page, so only the address of the file counts.

## 4 · Rules

A rule reads as a sentence: *If downloaded from* a site group, *files that are* in a file group *go to* a place.

- With no site group, the rule is for every site. With no file group, it is for every file.
- **More conditions** has the name, size, time of day, source and video details.
- **The first rule that fits wins.** Drag a rule up or down to change the order.
- The box at the bottom tests a link. It shows which rule fits, and where the file would go.

To see why a file is in its folder, select the download and choose **Downloads > Why Here?** (**Ctrl+I**).

### Give files a new name

A rule can hold rename lines. Each line says: if the name contains *this pattern*, rename the file to *that*. The first line that fits counts. If none fits, the file keeps its name.

The pattern is a regular expression. For example, `(.+?)[ .]S(\d\d)E(\d\d)` with the new name `{1|dots|title} S{2}E{3}.{ext}` makes a clean name for an episode. Point at a field to see the list of filters, such as `dots` and `title`. **Try a name** shows the result.

## 5 · Archives (trial)

This tab makes Accipio look inside each finished `.zip` and `.tar` file. It is off until you switch it on.

Below the list, Accipio then shows what is inside, where each file would go, and three choices:

- **Unpack as a folder in** a place that you choose
- **Sort them**: each file inside goes through your rules
- **Keep packed**

Tick **Do this every time for** to make a rule of your choice. After that, Accipio unpacks such archives without asking.

> [!WARNING]
> Choose **Keep the archive** for **Once the files are out** if you want to keep your archives. The other choice moves each archive to the Recycle Bin after unpacking. To get one back, restore it from there.

**Undo unpacking** deletes the unpacked files. Read [When Accipio unpacks an archive](your-files.md#when-accipio-unpacks-an-archive) first.

Accipio does not open files that are zips under another name (`.cbz`, `.epub`, `.docx`). It cannot open `.rar` and `.7z` files.

## Many files from one link

Paste one link with a pattern to get a series:

| Pattern | What it gives |
| --- | --- |
| `https://x.org/saga-[001-150].cbz` | the numbers 001 to 150 |
| `https://x.org/page[1-20:2].jpg` | every second number |
| `https://x.org/[a-z].pdf` | the letters a to z |
| `https://x.org/{intro,main}.mp3` | each name in the list |

The link opens in the Add box. Accipio checks each link before you add them. It asks first if the pattern makes more than 1,000 links.

## Move your rules to another PC

**Export…** saves your rules, places and groups in a file. It is also your only copy, so export them before a large change. **Import…** loads such a file.

> [!WARNING]
> Import a file only from a person you trust, and look at **1 · Places** before you press **OK**. The file decides where your downloads go. **Replace mine** also deletes all your own rules, places and groups. **Add to mine** keeps them.

The folder of **Default** and the settings are not part of the file.
