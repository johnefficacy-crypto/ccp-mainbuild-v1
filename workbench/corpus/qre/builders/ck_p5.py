"""QRE-CK-A part: booting and BIOS; file and folder management; operating systems and utilities; Windows shortcuts."""

S4 = ["1 only", "1 and 2 only", "2 and 3 only", "1, 2 and 3"]


def stmt(key):
    return key, [x for x in S4 if x != key]


def add_all(k):
    # ================= Booting, BIOS and system startup =================
    k.mt("ck-booting-bios")
    k.f("In computer terminology, what does POST stand for?",
        "Power-On Self-Test", ["Power-Off System Test", "Primary Operating System Test", "Peripheral Output Status Test"],
        "POST is the Power-On Self-Test, a set of diagnostic checks the firmware runs on core hardware as soon as the machine is switched on.",
        trap="POST runs before the operating system loads, not after it.")
    k.f("Starting a computer by switching it on from a completely powered-off state is called a:",
        "Cold boot", ["Warm boot", "Soft reset", "Hibernation"],
        "A cold (hard) boot starts the machine from a powered-off state. A warm boot restarts a machine that is already on, without cutting power.",
        trap="Restarting through the Restart option is a warm boot, not a cold boot.")
    k.f("The BIOS of a personal computer is stored in:",
        "A motherboard firmware chip", ["The main RAM modules", "The hard disk boot sector", "The CPU cache memory"],
        "BIOS is firmware held in a non-volatile ROM or flash chip on the motherboard, so it is available the moment power is applied.",
        trap="RAM is volatile and empty at power-on, so it cannot hold the BIOS.")
    k.f("The small program that loads the operating system into main memory when a computer starts is the:",
        "Bootstrap loader", ["Device driver", "Compiler", "Disk defragmenter"],
        "The bootstrap loader (boot loader) is the start-up routine that locates the operating system and loads it into memory.",
        trap="A device driver lets the OS talk to hardware; it does not load the OS.")
    k.f("Settings such as the system date, time and boot order kept by the BIOS are preserved when the PC is unplugged because of the:",
        "CMOS battery", ["Hard disk cache", "Power supply fan", "Virtual memory"],
        "BIOS settings live in a small CMOS memory that is kept alive by a coin-cell battery on the motherboard when mains power is off.",
        lv="L2", trap="The CMOS memory itself is volatile; it is the battery that preserves its contents.")
    k.f("In MS-DOS based computers, pressing Ctrl+Alt+Del was a common way to perform a:",
        "Warm boot", ["Cold boot", "Disk format", "System backup"],
        "In MS-DOS, Ctrl+Alt+Del restarted the computer without switching off power, which is a warm boot.",
        lv="L2", trap="A cold boot needs the power to be switched off and on again.",
        doubt=(1, "In later Windows versions Ctrl+Alt+Del opens a security screen instead of restarting; item is framed on MS-DOS."))
    k.o("Consider the following statements about disk partitioning schemes:\n1. A basic MBR disk supports a maximum of four primary partitions.\n2. GPT is the partitioning scheme normally used with UEFI firmware.\n3. MBR can address a disk of any size without limit.\nWhich of the statements given above is/are correct?",
        *stmt("1 and 2 only"),
        "MBR allows only four primary partitions and, with 512-byte sectors, cannot address beyond about 2 TB, so statement 3 is false. GPT is the partition table designed alongside UEFI.",
        trap="The 2 TB ceiling is a limitation of MBR, not of GPT.",
        doubt=(1, "The 2 TB MBR ceiling assumes 512-byte sectors; the four-primary limit applies to basic disks."))
    k.o("Which sequence correctly describes the normal start-up of a personal computer?",
        "Power on, POST, boot loader, OS kernel",
        [("Power on, boot loader, POST, OS kernel", "POST runs before the boot loader is located."),
         ("Power on, OS kernel, POST, boot loader", "The kernel is loaded last, not before POST."),
         ("POST, power on, OS kernel, boot loader", "Nothing can run before power is applied.")],
        "After power is applied, the firmware runs POST, then hands control to the boot loader found on the boot device, which loads the OS kernel.",
        lv="L2", trap="Candidates often place the boot loader before POST.")
    k.o("On a disk using the MBR scheme, the Master Boot Record is located in the:",
        "First sector of the disk",
        [("Last sector of the disk", "GPT keeps a backup header at the end, MBR does not."),
         ("Root folder of drive C:", "The MBR sits outside any file system."),
         ("CMOS memory chip", "CMOS holds firmware settings, not the boot record.")],
        "The MBR occupies the very first sector (sector 0) of the disk and holds the partition table and initial boot code.",
        lv="L2", trap="The MBR is not a file and does not appear inside any folder.")
    k.o("A computer shows a wrong date and time every time it is switched on after being unplugged overnight. The most likely cause is:",
        "A weak CMOS battery",
        [("A corrupted boot loader", "That would stop the OS loading, not reset the clock."),
         ("A full Recycle Bin", "Disk usage has no effect on the firmware clock."),
         ("A faulty keyboard driver", "Drivers load after boot and do not keep time.")],
        "The real-time clock and CMOS settings are powered by a small battery when mains power is off; when it weakens, date, time and settings reset.",
        trap="Software faults cannot explain settings being lost only when power is removed.")
    k.o("Secure Boot, a feature associated with UEFI firmware, is mainly intended to:",
        "Block unsigned start-up code",
        [("Encrypt all files on the disk", "That is disk encryption, a separate feature."),
         ("Shorten POST by skipping tests", "That describes fast-boot options, not Secure Boot."),
         ("Back up CMOS settings online", "Secure Boot has no backup function.")],
        "Secure Boot checks digital signatures on boot loaders and drivers at start-up so that tampered or unsigned code, such as bootkits, is not run.",
        trap="Secure Boot verifies start-up code; it does not encrypt data.")
    k.o("Consider the following statements:\n1. BIOS is firmware held in non-volatile memory on the motherboard.\n2. The order of devices the firmware tries for booting can be changed in the BIOS/UEFI setup.\n3. The bootstrap loader resides permanently in RAM even when power is off.\nWhich of the statements given above is/are correct?",
        *stmt("1 and 2 only"),
        "BIOS is non-volatile firmware, and its setup utility lets the user change the boot sequence, for example to boot from a USB drive. RAM is volatile and loses everything when power is off, so statement 3 is false.",
        lv="L2", trap="Nothing stays in RAM once power is removed.")

    # ================= File and folder management =================
    k.mt("ck-file-and-folder")
    k.f("What is the largest size of a single file that can be stored on a FAT32 volume?",
        "4 GB", ["2 GB", "16 GB", "2 TB"],
        "FAT32 stores file sizes in a 32-bit field, so a single file can be at most 4 GB (strictly 4 GB minus one byte).",
        trap="2 TB relates to MBR disk size, not FAT32 file size.")
    k.f("In Windows, which key combination deletes a selected file without sending it to the Recycle Bin?",
        "Shift+Delete", ["Ctrl+Delete", "Alt+Delete", "Ctrl+D"],
        "Shift+Delete deletes the item permanently, bypassing the Recycle Bin, after a confirmation prompt.",
        trap="Ctrl+D in File Explorer moves the item to the Recycle Bin like plain Delete.")
    k.f("A file named setup.exe is most likely a:",
        "Program file", ["Picture file", "Text document", "Compressed archive"],
        "The .exe extension marks an executable program file in Windows.",
        trap="Compressed archives commonly use extensions such as .zip or .rar.")
    k.f("In the path C:\\, the backslash after the drive letter represents the drive's:",
        "Root directory", ["Recycle Bin", "System registry", "Temporary folder"],
        "C:\\ denotes the root directory of drive C, the top-level folder from which all other folders on that drive branch out.",
        trap="The root directory is the top of the folder tree, not a special system folder.")
    k.f("Selecting a file, pressing Ctrl+X and then pressing Ctrl+V inside another folder will:",
        "Move the file", ["Copy the file", "Delete the file", "Rename the file"],
        "Ctrl+X cuts the item and Ctrl+V pastes it in the new location, so the file is moved rather than duplicated.",
        trap="Ctrl+C followed by Ctrl+V copies; Ctrl+X followed by Ctrl+V moves.")
    k.f("A file marked with the read-only attribute:",
        "Can be read but not edited", ["Cannot be opened at all", "Is hidden from the user", "Is erased on restart"],
        "The read-only attribute lets a file be opened and read but prevents changes from being saved over the original.",
        lv="L2", trap="Hiding a file is the job of the hidden attribute, not read-only.")
    k.o("Consider the following statements about the Windows Recycle Bin:\n1. Files deleted from a USB flash drive are normally placed in the Recycle Bin.\n2. Shift+Delete removes a file without placing it in the Recycle Bin.\n3. Restoring an item from the Recycle Bin returns it to its original folder.\nWhich of the statements given above is/are correct?",
        *stmt("2 and 3 only"),
        "The Recycle Bin normally covers fixed internal drives, so items deleted from a USB flash drive are usually removed permanently. Shift+Delete bypasses the bin, and Restore puts an item back in the folder it came from.",
        trap="Removable flash drives generally do not send deleted items to the Recycle Bin.",
        doubt=(1, "Recycle Bin handling of removable drives can vary with drive type and configuration."))
    k.o("In Windows File Explorer, dragging a file with the left mouse button and dropping it into a folder on a different drive, by default:",
        "Copies the file",
        [("Moves the file", "Moving is the default only within the same drive."),
         ("Creates a shortcut", "Shortcuts need Alt or a right-drag choice."),
         ("Deletes the file", "Dragging never deletes by default.")],
        "Explorer copies an item dragged to a different drive but moves it when dragged within the same drive; holding Shift forces a move and Ctrl forces a copy.",
        lv="L4", trap="The default depends on whether source and target are on the same drive.",
        doubt=(1, "Default drag behaviour is long-standing Explorer behaviour but is UI-specific."))
    k.o("Consider the following statements:\n1. NTFS supports permissions on individual files and folders.\n2. A single 6 GB video file can be saved on a FAT32 volume.\n3. NTFS keeps a journal of changes that helps recovery after a crash.\nWhich of the statements given above is/are correct?",
        "1 and 3 only", ["1 only", "2 and 3 only", "1, 2 and 3"],
        "NTFS offers file-level permissions and journaling, which FAT32 lacks. FAT32 cannot hold any single file larger than 4 GB, so statement 2 is false.",
        trap="FAT32's limit is on single file size, so a 6 GB file fails even on a large FAT32 volume.")
    k.o("Which of the following is an absolute path?",
        "C:\\Data\\may.docx",
        [("Data\\may.docx", "This is relative to some working folder."),
         ("..\\Data\\may.docx", "The .. means 'parent of the working folder', so it is relative."),
         (".\\may.docx", "The . means 'the working folder', so it is relative.")],
        "An absolute (full) path starts from the drive's root and names every folder down to the file, so it points to the same file wherever it is used.",
        lv="L2", trap="Paths beginning with . or .. are always relative.")
    k.o("Which statement about a file with the hidden attribute is correct?",
        "It still occupies disk space",
        [("It is stored in encrypted form", "Hiding is not encryption; anyone can reveal it."),
         ("It cannot be opened by any program", "Hidden files open normally if the path is known."),
         ("It is moved to the Recycle Bin", "Hiding does not delete or move a file.")],
        "The hidden attribute only stops a file from being listed by default; it remains on disk, uses space and can be shown by enabling hidden items in the view settings.",
        trap="Hidden is a display attribute, not a security measure.")
    k.o("Which of the following characters cannot be used in a Windows file name?",
        "?", ["-", "_", "&"],
        "Windows reserves the characters \\ / : * ? \" < > | in file names because they have special meaning in paths and wildcards.",
        lv="L2", trap="The question mark is a wildcard character, which is why it is reserved.")

    # ================= Operating systems, utilities and system software =================
    k.mt("ck-operating-systems")
    k.f("Which of the following is an example of system software?",
        "Linux", ["MS Word", "Tally accounting", "VLC media player"],
        "Linux is an operating system, which is system software that manages hardware and runs other programs; the others are application software.",
        trap="Software used for a specific user task is application software.")
    k.f("A device driver is a program that:",
        "Lets the OS control a hardware device",
        ["Converts source code to machine code", "Removes viruses from the disk", "Loads web pages from a server"],
        "A device driver translates OS requests into commands a particular hardware device, such as a printer, understands.",
        trap="Translating source code is the job of a compiler, not a driver.")
    k.f("The Disk Defragmenter utility improves performance by:",
        "Storing file parts contiguously",
        ["Deleting duplicate photographs", "Compressing every disk file", "Scanning files for viruses"],
        "Defragmentation rearranges scattered fragments of files into contiguous areas on a hard disk so they can be read faster.",
        trap="Freeing space by deleting files is Disk Cleanup, a different utility.")
    k.f("The part of an operating system that accepts user commands and passes them to the kernel is the:",
        "Shell", ["Compiler", "BIOS", "Cache"],
        "The shell is the user interface layer (command line or graphical) that interprets commands, while the kernel is the core that manages resources.",
        trap="The kernel is the core of the OS; the shell is the layer the user talks to.")
    k.f("An operating system that must respond to inputs within strict time limits, such as in air-traffic control, is a:",
        "Real-time OS", ["Batch OS", "Single-user OS", "Network OS"],
        "A real-time operating system guarantees a response within a fixed deadline, which is essential in control systems such as air-traffic control and industrial machinery.",
        lv="L2", trap="Batch systems run jobs without interaction and have no response deadline.")
    k.f("The Windows Disk Cleanup utility is mainly used to:",
        "Free space by removing junk files",
        ["Divide a disk into partitions", "Install new device drivers", "Repair the motherboard BIOS"],
        "Disk Cleanup finds temporary files, cached files and other items that can be safely removed to recover disk space.",
        trap="Disk Cleanup frees space; Defragmenter rearranges file fragments.")
    k.o("Consider the following statements:\n1. Multiprogramming keeps several programs in memory so the CPU can switch when one waits for input/output.\n2. A time-sharing system gives each user a short slice of CPU time in turn.\n3. A batch system groups similar jobs and runs them without user interaction.\nWhich of the statements given above is/are correct?",
        *stmt("1, 2 and 3"),
        "Multiprogramming raises CPU use by switching to another job during I/O waits, time-sharing extends this with short time slices for interactive users, and batch processing runs grouped jobs without interaction.",
        trap="Batch systems are non-interactive, which is exactly what statement 3 says.")
    k.o("Deciding which ready process gets the CPU next is part of which operating-system function?",
        "Process management",
        [("File management", "File management deals with storing and naming files."),
         ("Device management", "Device management handles I/O devices and drivers."),
         ("Security management", "Security handles access control, not CPU allocation.")],
        "CPU scheduling, creating and ending processes and handling their states are tasks of process management.",
        lv="L2", trap="Memory and CPU allocation are separate functions; CPU allocation belongs to process management.")
    k.o("Consider the following statements:\n1. Antivirus software is generally classed as utility software.\n2. Device drivers are a form of system software.\n3. A web browser is a form of system software.\nWhich of the statements given above is/are correct?",
        *stmt("1 and 2 only"),
        "Utilities such as antivirus and disk tools help maintain the system, and drivers are system software that link the OS to hardware. A browser serves a user task, so it is application software.",
        trap="Being widely installed does not make a program system software.",
        doubt=(1, "Some textbooks place utilities as a separate category rather than under system software."))
    k.o("An operating system that manages a group of independent networked computers so that they appear to users as a single system is a:",
        "Distributed OS",
        [("Real-time OS", "Real-time systems are defined by response deadlines."),
         ("Batch OS", "Batch systems run grouped jobs without interaction."),
         ("Embedded OS", "Embedded systems run inside a dedicated device.")],
        "A distributed operating system spreads processing and resources across several machines while presenting them as one coherent system.",
        trap="A network OS lets machines share resources but each remains visibly separate; a distributed OS hides that.",
        doubt=(1, "Textbook distinction between network OS and distributed OS is sometimes blurred."))
    k.o("Virtual memory allows a computer to run programs larger than physical RAM by using:",
        "Disk space as extra memory",
        [("The set of CPU registers", "Registers are tiny and hold only operands."),
         ("The CPU cache memory", "Cache is smaller and faster than RAM, not an extension of it."),
         ("The BIOS ROM chip", "ROM holds firmware and cannot be written freely.")],
        "Under virtual memory, the memory-management function swaps pages between RAM and a reserved area of secondary storage such as a page file.",
        trap="Cache speeds up RAM access; it does not enlarge the memory available.")
    k.o("SPOOL, the technique of holding print jobs on disk in a queue so the CPU can continue other work, stands for:",
        "Simultaneous Peripheral Operations On-Line",
        [("Sequential Peripheral Output On-Line", "Spooling is not limited to printers."),
         ("Shared Processing Of Output Lines Online", "Not the expansion of the acronym."),
         ("Simultaneous Program Operations On-Loop", "Not the expansion of the acronym.")],
        "Spooling buffers data for slow peripherals, typically printers, on disk so the CPU and the device can work at their own pace.",
        lv="L2", trap="Spooling uses disk as a buffer, not RAM alone.",
        doubt=(2, "The acronym expansion is the standard textbook one; some sources treat SPOOL as a backronym."))

    # ================= Windows shortcuts and desktop navigation =================
    k.mt("ck-windows-shortcuts")
    k.f("In Windows, which shortcut minimises all open windows to show the desktop?",
        "Win+D", ["Win+E", "Win+L", "Win+R"],
        "Win+D shows the desktop, and pressing it again restores the windows.",
        trap="Win+E opens File Explorer, not the desktop.")
    k.f("Which shortcut opens File Explorer in Windows?",
        "Win+E", ["Win+D", "Win+F1", "Ctrl+E"],
        "Win+E opens File Explorer (called Windows Explorer in older versions).",
        trap="Win+D shows the desktop.")
    k.f("A user leaving the desk wants to lock the Windows computer quickly. Which shortcut should be used?",
        "Win+L", ["Win+D", "Alt+F4", "Ctrl+L"],
        "Win+L locks the session immediately; open programs keep running and the password is needed to return.",
        trap="Alt+F4 closes a window, it does not lock the session.")
    k.f("In Windows File Explorer, which key renames a selected file?",
        "F2", ["F5", "F1", "F12"],
        "F2 puts the selected item's name into edit mode for renaming.",
        trap="F5 refreshes the view and F1 opens help.")
    k.f("Which shortcut closes the active program window in Windows?",
        "Alt+F4", ["Ctrl+F4", "Alt+Tab", "Win+D"],
        "Alt+F4 closes the active application window.",
        trap="Ctrl+F4 closes a document or tab inside a program, not the program itself.",
        doubt=(1, "Ctrl+F4 behaviour is program-specific."))
    k.f("Which shortcut selects all items in the open folder or all text in a document?",
        "Ctrl+A", ["Ctrl+S", "Ctrl+E", "Ctrl+Z"],
        "Ctrl+A is Select All in Windows and most applications.",
        trap="Ctrl+S saves and Ctrl+Z undoes.")
    k.o("Consider the following statements about Windows shortcuts:\n1. Ctrl+Shift+Esc opens the Run dialog box.\n2. Alt+Tab switches between open windows.\n3. Win+L locks the computer.\nWhich of the statements given above is/are correct?",
        *stmt("2 and 3 only"),
        "Ctrl+Shift+Esc opens Task Manager directly, while the Run dialog is opened with Win+R, so statement 1 is false. Alt+Tab and Win+L work as stated.",
        trap="Ctrl+Shift+Esc goes straight to Task Manager; Ctrl+Alt+Del shows a security screen first.")
    k.o("A user wants to open Notepad by typing its program name in a small command box. Which shortcut opens that box?",
        "Win+R",
        [("Win+E", "Opens File Explorer, not the Run box."),
         ("Ctrl+R", "Refreshes in many programs."),
         ("Alt+R", "Not a Windows-wide shortcut.")],
        "Win+R opens the Run dialog, where a program, folder or command name such as notepad can be typed and launched.",
        lv="L2", trap="Ctrl+R is a refresh or reply shortcut inside applications, not the Run dialog.")
    k.o("To move between two open applications using only the keyboard, a user should press:",
        "Alt+Tab",
        [("Ctrl+Tab", "Switches tabs inside one program."),
         ("Shift+Tab", "Moves focus backwards between controls."),
         ("Alt+F4", "Closes the active window.")],
        "Alt+Tab cycles through open application windows, whereas Ctrl+Tab moves between tabs within a single program such as a browser.",
        lv="L2", trap="Ctrl+Tab and Alt+Tab are often confused.")
    k.o("A file has just been deleted by mistake in File Explorer. Which shortcut, pressed immediately, reverses the deletion?",
        "Ctrl+Z",
        [("Ctrl+Y", "Redoes an action, the opposite of undo."),
         ("Ctrl+X", "Cuts the selected item."),
         ("Ctrl+D", "Deletes the selected item.")],
        "Ctrl+Z undoes the last file operation in File Explorer, including a delete to the Recycle Bin.",
        trap="Ctrl+Y redoes; it does not undo.",
        doubt=(1, "Undo of file operations is Explorer-specific and does not recover Shift+Delete deletions."))
    k.o("Which keyboard shortcut opens the context menu for a selected item, the same as a right-click?",
        "Shift+F10",
        [("Shift+F2", "Not the context-menu shortcut."),
         ("Ctrl+F10", "Not the context-menu shortcut."),
         ("Alt+F10", "Not the context-menu shortcut.")],
        "Shift+F10 opens the shortcut (context) menu for the selected item, which is useful when no mouse is available.",
        lv="L4", trap="F10 alone activates the menu bar, not the context menu.",
        doubt=(1, "Behaviour of plain F10 differs between programs."))
    k.o("Consider the following statements about Windows desktop navigation:\n1. Pressing Alt+F4 on the desktop with no window active opens the Shut Down Windows dialog.\n2. Pressing Win+D a second time restores the windows that were minimised.\n3. Ctrl+A in a folder window selects every item in that folder.\nWhich of the statements given above is/are correct?",
        *stmt("1, 2 and 3"),
        "Alt+F4 with the desktop in focus brings up the shut-down dialog, Win+D toggles between the desktop and the open windows, and Ctrl+A selects all items in a folder.",
        trap="Alt+F4 on the desktop does not close the desktop; it offers shut-down options.",
        doubt=(1, "Shut Down dialog wording differs slightly between Windows versions."))
