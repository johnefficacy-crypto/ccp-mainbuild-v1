"""QRE-CK-A part: Computer Fundamentals and Evolution; Cyber Security and Digital Literacy (formats, safe computing, malware)."""

S = "Which of the statements given above is/are correct?"


def add_all(k):
    # ================= Computer fundamentals and basic terminology =================
    k.mt("ck-computer-fundamentals")
    k.f("Which component of a computer is commonly described as its 'brain'?",
        "CPU", ["RAM", "Hard disk", "Monitor"],
        "The Central Processing Unit interprets and executes instructions and coordinates all other parts. "
        "RAM only holds data temporarily, and the hard disk only stores it.",
        trap="RAM is working memory, not the unit that executes instructions.")
    k.f("What is the full form of ALU?",
        "Arithmetic Logic Unit", ["Array Logic Unit", "Arithmetic Linear Unit", "Applied Logic Unit"],
        "The Arithmetic Logic Unit is the part of the CPU that performs arithmetic and logical operations such as comparisons.")
    k.f("The physical, tangible parts of a computer system, such as the keyboard and motherboard, are called:",
        "Hardware", ["Software", "Freeware", "Shareware"],
        "Hardware is everything that can be physically touched. "
        "Software, freeware and shareware are all programs, which are intangible.")
    k.f("Raw facts that have been processed into a meaningful and useful form are called:",
        "Information", ["Input", "Instruction", "Index"],
        "Data are raw, unorganised facts; after processing they become information that supports decisions.",
        trap="Input is the raw data fed in, not the processed result.")
    k.f("Software permanently stored on a ROM or flash chip to control a hardware device at a low level is called:",
        "Firmware", ["Middleware", "Shareware", "Malware"],
        "Firmware is program code embedded in non-volatile memory on a device, such as the BIOS on a motherboard.", lv="L2")
    k.o("Consider the following statements about the CPU:\n"
        "1. The control unit performs arithmetic calculations on data.\n"
        "2. The ALU carries out logical comparisons such as 'greater than' or 'equal to'.\n"
        "3. The control unit directs the flow of data between the processor, memory and I/O devices.\n" + S,
        "2 and 3 only", ["1 and 2 only", "1 and 3 only", "1, 2 and 3"],
        "Arithmetic and logical operations are done by the ALU, not the control unit, so statement 1 is wrong. "
        "The control unit fetches and decodes instructions and coordinates data movement, so statements 2 and 3 are correct.",
        lv="L2")
    k.o("A bank needs a machine that can process millions of account transactions reliably while serving thousands of "
        "terminals simultaneously. Which class of computer is designed primarily for this role?",
        "Mainframe", [("Supercomputer", "optimised for very fast numerical computation, such as weather modelling"),
                      ("Workstation", "a powerful single-user machine"),
                      ("Microcomputer", "a personal computer for one user")],
        "Mainframes are built for high-volume transaction processing, many concurrent users and high reliability. "
        "Supercomputers are designed instead for raw calculation speed on complex scientific problems.",
        trap="Supercomputers are faster at calculation but are not built for bulk transaction processing.")
    k.o("An intensive-care monitor measures a patient's continuously varying signals and converts them into discrete values "
        "for computation and display. Such a machine is best classified as a:",
        "Hybrid computer", ["Analogue computer", "Digital computer", "Optical computer"],
        "A hybrid computer combines analogue measurement of continuous quantities with digital processing. "
        "Hospital ICU monitors are the standard textbook example of hybrid computers.",
        doubt=(2, "Textbook classification; many modern monitors are effectively digital systems with analogue sensors."))
    k.o("Consider the following statements:\n"
        "1. In the von Neumann architecture, program instructions and data are held in the same memory.\n"
        "2. The Harvard architecture uses separate memories and pathways for instructions and data.\n"
        "3. The 'von Neumann bottleneck' refers to the limited transfer rate between the CPU and memory.\n" + S,
        "1, 2 and 3", ["1 and 2 only", "2 and 3 only", "1 only"],
        "The stored-program concept keeps instructions and data in one memory, while Harvard designs separate them. "
        "Because instructions and data share one path, the CPU often waits on memory, which is the von Neumann bottleneck.")
    k.o("The principle that a computer's output can be no more accurate than the input supplied to it is known as:",
        "GIGO", ["FIFO", "LIFO", "WYSIWYG"],
        "GIGO stands for 'Garbage In, Garbage Out': a computer processes whatever it is given without judging its quality. "
        "FIFO and LIFO are queue and stack orderings, and WYSIWYG describes on-screen editing.", lv="L2")
    k.o("A customer withdraws cash at an ATM and the account balance is debited at that very moment. "
        "This is an example of:",
        "Real-time processing", ["Batch processing", "Deferred processing", "Offline processing"],
        "In real-time processing each transaction updates the records immediately as it occurs. "
        "Batch processing collects transactions and processes them together later, such as end-of-day interest runs.",
        lv="L2")
    k.o("A microcontroller-based system dedicated to a single fixed function inside a larger device, such as a washing "
        "machine controller, is called a(n):",
        "Embedded system", ["Distributed system", "Expert system", "Time-sharing system"],
        "An embedded system is a special-purpose computer built into a device to perform a specific task. "
        "An expert system is AI software that mimics human expertise, which is a different idea.", lv="L2")

    # ================= Emerging computing paradigms =================
    k.mt("ck-emerging-computing")
    k.f("Delivery of computing resources such as storage, servers and software over the internet on a pay-as-you-use "
        "basis is called:",
        "Cloud computing", ["Grid computing", "Edge computing", "Batch computing"],
        "Cloud computing provides on-demand access to shared resources over a network, billed by usage.")
    k.f("What is the full form of IoT?",
        "Internet of Things", ["Internet of Technology", "Integration of Things", "Interface of Tools"],
        "The Internet of Things is the network of physical devices fitted with sensors and software that exchange data over the internet.")
    k.f("In cloud computing, what does SaaS stand for?",
        "Software as a Service", ["System as a Service", "Storage as a Service", "Server as a Service"],
        "Software as a Service delivers ready-to-use applications over the internet, with the provider managing everything underneath.")
    k.f("A web-based email service that users open through a browser without installing anything is an example of which "
        "cloud service model?",
        "SaaS", ["IaaS", "PaaS", "DaaS"],
        "The user simply consumes a finished application, which is the defining feature of Software as a Service.", lv="L2",
        trap="IaaS gives raw virtual machines and PaaS gives a development platform, not a finished application.")
    k.f("The basic unit of information in a quantum computer is the:",
        "Qubit", ["Bit", "Byte", "Pixel"],
        "A qubit can exist in a superposition of 0 and 1, unlike a classical bit, which is always either 0 or 1.")
    k.o("Consider the following statements about cloud service models:\n"
        "1. In IaaS, the provider manages the physical hardware while the customer manages the operating system and applications.\n"
        "2. In PaaS, the customer is responsible for patching the underlying operating system.\n"
        "3. In SaaS, the provider manages both the application and the infrastructure beneath it.\n" + S,
        "1 and 3 only", ["1 and 2 only", "2 and 3 only", "1, 2 and 3"],
        "In PaaS the provider manages the operating system and runtime, and the customer only deploys code and data, so statement 2 is wrong. "
        "IaaS leaves the OS and above to the customer, while SaaS leaves almost nothing to the customer.",
        basis="NIST SP 800-145 (The NIST Definition of Cloud Computing)")
    k.o("Analysing data from factory sensors on a nearby gateway, rather than sending it to a distant data centre, in order "
        "to reduce latency is called:",
        "Edge computing", ["Grid computing", "Cloud computing", "Utility computing"],
        "Edge computing processes data close to where it is generated, cutting delay and bandwidth use. "
        "Cloud computing centralises processing in remote data centres.")
    k.o("Pooling the idle resources of many geographically dispersed, loosely coupled computers belonging to different "
        "owners to work on one large problem is known as:",
        "Grid computing", [("Cluster computing", "uses tightly coupled machines, usually at one site under one owner"),
                           ("Edge computing", "processes data near its source"),
                           ("Serverless computing", "a cloud execution model for running functions")],
        "Grid computing links heterogeneous, distributed machines into a virtual supercomputer. "
        "Cluster computing, by contrast, uses tightly coupled, usually co-located nodes managed as one system.",
        doubt=(1, "Grid and cluster boundaries are blurred in practice; key rests on the 'dispersed, loosely coupled' wording."))
    k.o("A cloud infrastructure provisioned for exclusive use by several organisations that share common concerns, such as "
        "a group of banks with the same compliance needs, is a:",
        "Community cloud", ["Public cloud", "Private cloud", "Hybrid cloud"],
        "The NIST definition lists four deployment models: private, community, public and hybrid. "
        "A community cloud serves a specific group of organisations with shared requirements.",
        basis="NIST SP 800-145 (The NIST Definition of Cloud Computing)")
    k.o("Consider the following as characteristics of cloud computing under the NIST definition:\n"
        "1. On-demand self-service\n"
        "2. Rapid elasticity\n"
        "3. Dedicated single-tenant hardware for each consumer\n" + S,
        "1 and 2 only", ["2 and 3 only", "1 and 3 only", "1, 2 and 3"],
        "NIST lists on-demand self-service, broad network access, resource pooling, rapid elasticity and measured service. "
        "Resource pooling is multi-tenant, so dedicated single-tenant hardware is not an essential characteristic.",
        basis="NIST SP 800-145 (The NIST Definition of Cloud Computing)")
    k.o("The software layer that creates and runs virtual machines by abstracting the physical hardware is called a:",
        "Hypervisor", ["Assembler", "Bootloader", "Device driver"],
        "A hypervisor, or virtual machine monitor, lets several operating systems share one physical machine. "
        "Virtualisation through hypervisors is the foundation of IaaS clouds.", lv="L2")
    k.o("Consider the following statements about blockchain:\n"
        "1. Each block contains a cryptographic hash of the previous block.\n"
        "2. Permissioned blockchains restrict who may validate transactions.\n"
        "3. Data written to a public blockchain can be freely edited later by any node.\n" + S,
        "1 and 2 only", ["1 only", "2 and 3 only", "1, 2 and 3"],
        "Hash-linking makes the chain tamper-evident, so altering a recorded block would break every later link and is rejected by consensus. "
        "Permissioned ledgers, often used by banks, admit only approved validators.")

    # ================= Generations of computers and hardware evolution =================
    k.mt("ck-generations-of-computers")
    k.f("First-generation computers used which electronic component?",
        "Vacuum tubes", ["Transistors", "Integrated circuits", "Microprocessors"],
        "First-generation machines such as ENIAC used thousands of vacuum tubes, which were bulky and generated a lot of heat.")
    k.f("Transistors replaced vacuum tubes in which generation of computers?",
        "Second", ["First", "Third", "Fourth"],
        "Second-generation computers used transistors, which were smaller, cheaper, cooler and more reliable than vacuum tubes.")
    k.f("Third-generation computers are characterised by the use of:",
        "Integrated circuits", ["Vacuum tubes", "Transistors only", "Magnetic drums"],
        "Integrated circuits placed many transistors on a single silicon chip, shrinking computers and raising speed.")
    k.f("The microprocessor, built using VLSI technology, is the hallmark of which generation of computers?",
        "Fourth", ["Second", "Third", "First"],
        "Fourth-generation computers placed the whole CPU on a single chip, which made personal computers possible.")
    k.f("Fifth-generation computers are chiefly associated with:",
        "Artificial intelligence", ["Punched cards", "Magnetic drums", "Vacuum tubes"],
        "The fifth generation aims at machines that use artificial intelligence and natural-language processing, built on parallel processing.")
    k.o("Consider the following statements:\n"
        "1. First-generation computers were programmed mainly in machine language.\n"
        "2. High-level languages such as FORTRAN and COBOL came into use during the second generation.\n"
        "3. Third-generation computers introduced keyboards, monitors and operating systems that allowed multiprogramming.\n" + S,
        "1, 2 and 3", ["1 and 2 only", "2 and 3 only", "1 and 3 only"],
        "All three are the standard descriptions of these generations. "
        "Machine language dominated the first generation, early high-level languages arrived with transistors, and ICs brought interactive terminals and operating systems.",
        lv="L2", doubt=(2, "Generation boundaries are textbook generalisations; FORTRAN appeared in 1957 at the first/second transition."))
    k.o("Which sequence correctly orders these switching technologies from oldest to newest?",
        "Valve, transistor, IC, VLSI chip", ["Transistor, valve, IC, VLSI chip", "Valve, IC, transistor, VLSI chip",
                                              "Valve, transistor, VLSI chip, IC"],
        "Vacuum tubes (valves) gave way to transistors, then integrated circuits, and then very-large-scale integration.",
        lv="L2")
    k.o("The transistor, which made second-generation computers possible, was invented in 1947 at:",
        "Bell Laboratories", ["IBM", "Intel", "Xerox PARC"],
        "John Bardeen, Walter Brattain and William Shockley built the first transistor at Bell Labs in 1947. "
        "Intel was founded only in 1968.", lv="L2")
    k.o("The integrated circuit is credited to two inventors who worked independently: Jack Kilby of Texas Instruments and:",
        "Robert Noyce", ["Gordon Moore", "William Shockley", "Ted Hoff"],
        "Kilby built a germanium IC in 1958 and Noyce, at Fairchild Semiconductor, developed a practical silicon IC in 1959. "
        "Ted Hoff is associated with the Intel 4004 microprocessor.",
        doubt=(1, "Years 1958/1959 widely cited; joint credit is standard but Kilby alone received the Nobel Prize."))
    k.o("Which is widely regarded as the first commercially available single-chip microprocessor?",
        "Intel 4004", ["Intel 8086", "Zilog Z80", "Motorola 6800"],
        "The 4-bit Intel 4004, released in 1971, placed a complete CPU on one chip. "
        "The 8086, Z80 and 6800 all came later in the 1970s.",
        doubt=(1, "Some historians cite earlier or contemporaneous chips (e.g. TMS1000, CADC); 4004 is the standard exam answer."))
    k.o("Moore's law, in its commonly cited form, predicts that roughly every two years the following approximately doubles:",
        "Transistors per chip", ["Processor clock speed", "Cost of a chip", "Hard disk capacity"],
        "Gordon Moore observed that the number of transistors on an integrated circuit doubles about every two years. "
        "Clock speed is often confused with it but is not what the law describes.",
        doubt=(1, "Moore's original 1965 paper said yearly; revised to two years in 1975. Exam usage is 'about two years'."))
    k.o("Which sequence correctly orders scales of integration from the fewest to the most components per chip?",
        "SSI, MSI, LSI, VLSI", ["MSI, SSI, LSI, VLSI", "SSI, LSI, MSI, VLSI", "SSI, MSI, VLSI, LSI"],
        "Small-scale, medium-scale, large-scale and very-large-scale integration describe progressively denser chips. "
        "VLSI made the single-chip microprocessor of the fourth generation possible.", lv="L2")

    # ================= Pioneers and landmarks in computing history =================
    k.mt("ck-pioneers-and-landmarks")
    k.f("Who is popularly known as the 'Father of the Computer'?",
        "Charles Babbage", ["Alan Turing", "John von Neumann", "Blaise Pascal"],
        "Charles Babbage designed the Difference Engine and the Analytical Engine, the first concept of a programmable mechanical computer.")
    k.f("Who is widely regarded as the first computer programmer for her notes on the Analytical Engine?",
        "Ada Lovelace", ["Grace Hopper", "Margaret Hamilton", "Hedy Lamarr"],
        "Ada Lovelace published an algorithm for computing Bernoulli numbers on Babbage's Analytical Engine in 1843.",
        doubt=(1, "Attribution as 'first programmer' is conventional; some historians credit Babbage's own earlier programs."))
    k.f("The World Wide Web was invented by:",
        "Tim Berners-Lee", ["Vint Cerf", "Bill Gates", "Ray Tomlinson"],
        "Tim Berners-Lee proposed the Web at CERN in 1989, creating HTTP, HTML and the first browser.",
        trap="Vint Cerf co-designed TCP/IP, the internet's protocols, not the Web.")
    k.f("The 'Pascaline', an early mechanical adding machine, was invented by:",
        "Blaise Pascal", ["Gottfried Leibniz", "John Napier", "Charles Babbage"],
        "Blaise Pascal built the Pascaline in the 1640s to help with tax calculations.")
    k.f("Herman Hollerith is best known for developing which invention used for the 1890 United States census?",
        "Punched-card tabulator", ["Difference engine", "Slide rule", "Napier's bones"],
        "Hollerith's electromechanical punched-card tabulating machine sharply cut census processing time. "
        "His company later became part of IBM.")
    k.o("Consider the following statements about Charles Babbage's Analytical Engine:\n"
        "1. Its design separated a 'mill' for processing from a 'store' for memory.\n"
        "2. It was to be programmed using punched cards adapted from the Jacquard loom.\n"
        "3. It was fully built and operated during Babbage's lifetime.\n" + S,
        "1 and 2 only", ["1 only", "2 and 3 only", "1, 2 and 3"],
        "The mill and store anticipate the modern CPU and memory, and punched cards were to supply instructions. "
        "The engine was never completed in Babbage's lifetime, so statement 3 is wrong.")
    k.o("The abstract model of computation described by Alan Turing in 1936, consisting of an unbounded tape and a "
        "read/write head following a table of rules, is the:",
        "Turing machine", ["Difference engine", "Von Neumann machine", "Analytical engine"],
        "The Turing machine defines what is computable in principle and underpins theoretical computer science. "
        "It was a mathematical model, not a physical computer.")
    k.o("Dennis Ritchie developed the C programming language at Bell Labs and co-created which operating system with Ken Thompson?",
        "UNIX", ["MS-DOS", "Linux", "CP/M"],
        "UNIX was developed at Bell Labs from 1969 and was later largely rewritten in C, making it portable. "
        "Linux is a later UNIX-like kernel by Linus Torvalds.", lv="L2")
    k.o("ENIAC, often cited as the first general-purpose electronic digital computer, was designed at the University of "
        "Pennsylvania by:",
        "Eckert and Mauchly", ["Aiken and Hopper", "Hewlett and Packard", "Wilkes and Turing"],
        "John Mauchly and Presper Eckert led the ENIAC project, completed in the mid-1940s. "
        "Howard Aiken and Grace Hopper are associated with the electromechanical Harvard Mark I.")
    k.o("The Linux kernel was first released in 1991 by:",
        "Linus Torvalds", ["Richard Stallman", "Ken Thompson", "Andrew Tanenbaum"],
        "Linus Torvalds wrote Linux as a student in Finland and released it as free software. "
        "Richard Stallman founded the GNU Project, whose tools are commonly combined with the Linux kernel.", lv="L2")
    k.o("Consider the following pairs of pioneer and contribution:\n"
        "1. John von Neumann - stored-program computer architecture\n"
        "2. Tim Berners-Lee - the TCP/IP protocol suite\n"
        "3. Ray Tomlinson - network email using the '@' symbol\n"
        "Which of the pairs given above is/are correctly matched?",
        "1 and 3 only", ["1 and 2 only", "2 and 3 only", "1, 2 and 3"],
        "TCP/IP was designed by Vint Cerf and Robert Kahn, while Berners-Lee created the World Wide Web. "
        "Von Neumann described the stored-program design, and Tomlinson sent the first networked email on ARPANET.")
    k.o("PARAM, the indigenous supercomputer series that made India a supercomputing nation, was developed by:",
        "C-DAC", ["ISRO", "BARC", "DRDO"],
        "The Centre for Development of Advanced Computing (C-DAC), Pune, built PARAM 8000 in 1991 after India was denied supercomputer imports.",
        lv="L2", doubt=(1, "PARAM 8000 year commonly given as 1991; some sources say 1990."))

    # ================= Programming languages and their generations =================
    k.mt("ck-programming-languages")
    k.f("A language written entirely in binary digits (0s and 1s) that the CPU executes directly is called:",
        "Machine language", ["Assembly language", "High-level language", "Scripting language"],
        "Machine language is the first-generation language and needs no translation.")
    k.f("Which program converts assembly language into machine code?",
        "Assembler", ["Compiler", "Interpreter", "Linker"],
        "An assembler translates mnemonics such as ADD and MOV into machine instructions.",
        trap="A compiler translates high-level languages, not assembly mnemonics.")
    k.f("Which translator converts an entire high-level program into machine code in one go before execution?",
        "Compiler", ["Interpreter", "Assembler", "Loader"],
        "A compiler translates the whole source program at once into object code, whereas an interpreter translates and runs it statement by statement.")
    k.f("COBOL was designed primarily for:",
        "Business data processing", ["Scientific computation", "Artificial intelligence", "Systems programming"],
        "COBOL stands for Common Business-Oriented Language and is long used in banking and payroll systems.")
    k.f("FORTRAN, one of the earliest high-level languages, takes its name from:",
        "Formula Translation", ["Formal Translation", "Format Transfer", "Function Translator"],
        "FORTRAN, developed at IBM in the 1950s, was designed for scientific and engineering calculations.")
    k.o("Consider the following statements:\n"
        "1. A compiled program can be executed without the compiler being present.\n"
        "2. An interpreter typically reports errors one line at a time and stops at the first error.\n"
        "3. Interpreted programs generally run faster than equivalent compiled programs.\n" + S,
        "1 and 2 only", ["2 and 3 only", "1 only", "1, 2 and 3"],
        "Compilation produces a standalone executable, while an interpreter must be present each time and halts at the first error. "
        "Because interpretation translates during every run, it is generally slower, so statement 3 is wrong.")
    k.o("SQL, in which the user states what data is wanted rather than how to retrieve it, is usually classed as a:",
        "Fourth-generation language", ["Third-generation language", "Second-generation language", "Fifth-generation language"],
        "Fourth-generation languages are non-procedural and closer to human language, with query languages such as SQL the standard example.",
        doubt=(1, "Generation labels are informal; SQL as 4GL is the standard exam classification."))
    k.o("Prolog, a declarative logic-programming language used in artificial intelligence, is commonly classed as a:",
        "Fifth-generation language", ["Fourth-generation language", "Third-generation language", "Second-generation language"],
        "Fifth-generation languages solve problems through constraints and logic rather than written algorithms, and Prolog is the usual example.",
        doubt=(2, "Generation labels are informal; some texts call Prolog a 4GL or simply a declarative 3GL."))
    k.o("Which program combines separately compiled object modules and library routines into a single executable file?",
        "Linker", [("Loader", "places an already-built executable into memory for running"),
                   ("Debugger", "helps find errors"), ("Assembler", "translates assembly code")],
        "The linker resolves references between object files and libraries to produce one executable. "
        "The loader later copies that executable into main memory for execution.",
        trap="The loader runs after the linker; it loads, it does not combine modules.")
    k.o("Java source code is compiled into an intermediate, platform-independent form that the Java Virtual Machine "
        "executes. This intermediate form is called:",
        "Bytecode", ["Machine code", "Assembly code", "Pseudocode"],
        "Bytecode lets the same compiled Java program run on any machine with a JVM, the basis of 'write once, run anywhere'. "
        "Pseudocode is an informal design notation, not executable.", lv="L2")
    k.o("Consider the following statements about object-oriented programming:\n"
        "1. Encapsulation bundles data with the methods that operate on it.\n"
        "2. Inheritance lets a class acquire the properties of another class.\n"
        "3. C is an object-oriented language.\n" + S,
        "1 and 2 only", ["1 only", "2 and 3 only", "1, 2 and 3"],
        "Encapsulation and inheritance are core OOP principles, along with polymorphism and abstraction. "
        "C is a procedural language, while C++ added object orientation.")
    k.o("Which feature is characteristic of assembly language but NOT of a high-level language?",
        "Machine-specific mnemonics", ["Portability across CPUs", "English-like statements", "Automatic memory handling"],
        "Assembly uses mnemonics that map almost one-to-one onto a particular processor's instructions, so it is machine dependent. "
        "High-level languages are portable and closer to human language.")

    # ================= File formats, encoding standards and multimedia =================
    k.mt("ck-file-formats")
    k.f("What is the full form of ASCII?",
        "American Standard Code for Information Interchange",
        ["American Standard Code for Internal Interchange", "American Standard Code for Information Integration",
         "American System Code for Information Interchange"],
        "ASCII is a character-encoding standard that assigns numeric codes to letters, digits and control characters.",
        basis="ASCII standard (ANSI X3.4)")
    k.f("How many bits does standard ASCII use to represent each character?",
        "7", ["8", "16", "32"],
        "Standard ASCII is a 7-bit code giving 128 characters. "
        "Extended ASCII variants use 8 bits for 256 characters.", basis="ASCII standard (ANSI X3.4)", lv="L2",
        trap="8 bits is extended ASCII, not standard ASCII.")
    k.f("Which file extension denotes a compressed archive?",
        ".zip", [".txt", ".bmp", ".wav"],
        "ZIP archives bundle and compress files losslessly. "
        "TXT is plain text, BMP an uncompressed bitmap image and WAV an audio file.")
    k.f("What is the full form of PDF?",
        "Portable Document Format", ["Printable Document Format", "Portable Data File", "Public Document Format"],
        "PDF, developed by Adobe, preserves a document's layout across devices and operating systems.")
    k.f("Which image format is commonly used for digital photographs and uses lossy compression?",
        "JPEG", ["PNG", "BMP", "GIF"],
        "JPEG discards detail the eye barely notices to give small photo files. "
        "PNG and GIF are lossless, and BMP is usually uncompressed.", lv="L2")
    k.o("Consider the following statements:\n"
        "1. PNG uses lossless compression.\n"
        "2. JPEG reduces file size by permanently discarding some image data.\n"
        "3. A GIF image can display millions of colours in a single frame.\n" + S,
        "1 and 2 only", ["1 only", "2 and 3 only", "1, 2 and 3"],
        "PNG is lossless and JPEG is lossy. "
        "GIF uses an 8-bit palette of at most 256 colours per frame, so statement 3 is wrong.",
        doubt=(1, "GIF technically allows multiple palettes across frames; the 256-colour limit per frame is the standard teaching."))
    k.o("Which encoding standard is designed to represent the characters of virtually all the world's writing systems, "
        "including Devanagari, in a single scheme?",
        "Unicode", ["ASCII", "EBCDIC", "BCD"],
        "Unicode assigns a unique code point to every character across scripts, which ASCII and EBCDIC cannot do. "
        "BCD is a way of coding decimal digits, not text.", basis="Unicode standard", lv="L2")
    k.o("Why is UTF-8 backward compatible with ASCII?",
        "ASCII codes map to one byte", ["It uses fixed 4-byte codes", "It drops non-Latin scripts",
                                            "It stores text as images"],
        "UTF-8 encodes the first 128 code points in one byte, identical to ASCII, and uses two to four bytes for other characters. "
        "So any plain ASCII file is already valid UTF-8.", basis="Unicode standard (UTF-8, RFC 3629)")
    k.o("EBCDIC, an 8-bit character encoding, is chiefly associated with:",
        "IBM mainframes", ["Apple Macintosh", "Unix workstations", "Android phones"],
        "EBCDIC (Extended Binary Coded Decimal Interchange Code) was developed by IBM for its mainframe systems. "
        "Most other platforms use ASCII-based encodings.")
    k.o("A logo must be scaled from a visiting card to a billboard without any loss of sharpness. Which format suits this best?",
        "SVG", ["JPEG", "BMP", "GIF"],
        "SVG is a vector format that stores shapes as mathematical descriptions, so it scales without pixelation. "
        "JPEG, BMP and GIF are raster formats that blur or pixelate when enlarged.")
    k.o("A MIDI file differs from a WAV file mainly because a MIDI file stores:",
        "Note events, not sound", ["Lossy sampled audio", "Raw sampled audio", "Audio and video"],
        "MIDI records instructions such as which note to play, when and how loud, and a synthesiser produces the sound. "
        "WAV stores sampled audio waveforms, usually uncompressed.")
    k.o("What is the uncompressed size of an 800 x 600 pixel image stored with 24-bit colour (ignoring headers)?",
        "1,440,000 bytes", ["480,000 bytes", "11,520,000 bytes", "4,320,000 bytes"],
        "Each pixel needs 24 bits or 3 bytes, so 800 x 600 x 3 = 1,440,000 bytes. "
        "11,520,000 is the same size counted in bits.", lv="L3",
        trap="11,520,000 is bits, not bytes.")

    # ================= Firewalls, phishing and safe computing =================
    k.mt("ck-firewalls-phishing")
    k.f("The main function of a firewall is to:",
        "Filter network traffic", ["Increase bandwidth", "Back up files", "Defragment disks"],
        "A firewall monitors incoming and outgoing traffic and allows or blocks it according to security rules.")
    k.f("A fraudulent email that imitates a bank in order to trick customers into revealing passwords is an example of:",
        "Phishing", ["Spamming", "Pharming", "Sniffing"],
        "Phishing uses deceptive messages to lure victims into giving up credentials. "
        "Spam is merely unsolicited bulk mail, and pharming redirects users through tampered DNS.",
        trap="Spam is unwanted mail; phishing specifically aims to steal information by deception.")
    k.f("Vishing is a form of phishing carried out through:",
        "Voice calls", ["SMS messages", "Emails", "QR codes"],
        "Vishing (voice phishing) uses telephone calls, often posing as bank staff, to extract OTPs or card details.")
    k.f("Smishing is a form of phishing carried out through:",
        "SMS messages", ["Voice calls", "Emails", "Social media posts"],
        "Smishing (SMS phishing) sends text messages with fake links or numbers to steal information.")
    k.f("A padlock icon with 'https' in a browser's address bar indicates that:",
        "The connection is encrypted", ["The site is government-owned", "The site is free of malware",
                                        "The page loads faster"],
        "HTTPS means data between browser and server is encrypted using TLS. "
        "It does not by itself prove that the site is genuine, since phishing sites can also use HTTPS.", lv="L2",
        trap="A padlock shows encryption, not that the site is trustworthy.")
    k.f("What is the full form of OTP in online banking security?",
        "One-Time Password", ["Online Transfer Password", "Original Token Pin", "Online Transaction Protocol"],
        "An OTP is valid for a single login or transaction, so a stolen code cannot be reused.")
    k.o("Consider the following statements about firewalls:\n"
        "1. A packet-filtering firewall examines header information such as source and destination IP addresses and ports.\n"
        "2. A stateful inspection firewall tracks the state of active connections.\n"
        "3. An application-level gateway (proxy firewall) can inspect traffic content at the application layer.\n" + S,
        "1, 2 and 3", ["1 and 2 only", "2 and 3 only", "1 only"],
        "All three describe standard firewall types in increasing depth of inspection. "
        "Packet filters look only at headers, stateful firewalls add connection context, and proxies examine application data.")
    k.o("Which of the following combinations is genuine two-factor authentication?",
        "Password and phone OTP", [("Password and security question", "both are things the user knows"),
                                   ("PIN and password", "both are knowledge factors"),
                                   ("Username and password", "a username is an identifier, not a factor")],
        "Two-factor authentication needs factors from different categories: something you know, have or are. "
        "A password (knowledge) plus an OTP sent to a registered phone (possession) qualifies.")
    k.o("Customers who type a bank's correct web address are silently redirected to a fake site because DNS records have "
        "been tampered with. This attack is called:",
        "Pharming", ["Phishing", "Vishing", "Spamming"],
        "Pharming manipulates DNS or host files so that a correct URL leads to a fraudulent site, needing no deceptive link. "
        "Phishing, by contrast, relies on tricking the user into clicking a fake link.",
        trap="Phishing needs the victim to follow a bait link; pharming works even when the URL is typed correctly.")
    k.o("Consider the following statements:\n"
        "1. Symmetric encryption uses the same key for encryption and decryption.\n"
        "2. In asymmetric encryption, data encrypted with the recipient's public key is decrypted with the recipient's private key.\n"
        "3. AES is an asymmetric encryption algorithm.\n" + S,
        "1 and 2 only", ["1 only", "2 and 3 only", "1, 2 and 3"],
        "AES is a symmetric block cipher, whereas RSA is the classic asymmetric algorithm, so statement 3 is wrong. "
        "Public-key encryption lets anyone encrypt but only the private-key holder decrypt.")
    k.o("In a digital signature scheme, the sender signs a message using:",
        "Own private key", ["Own public key", "Receiver's public key", "Receiver's private key"],
        "The sender signs with their private key, and anyone can verify the signature with the sender's public key. "
        "This proves origin and integrity, and supports non-repudiation.",
        trap="Encrypting for confidentiality uses the receiver's public key; signing uses the sender's private key.")
    k.o("An attacker phones a branch employee, poses as the IT helpdesk and persuades the employee to reveal a password. "
        "This is an example of:",
        "Social engineering", ["Brute-force attack", "SQL injection", "Denial of service"],
        "Social engineering manipulates people rather than exploiting technical flaws. "
        "Brute force guesses passwords mechanically, and SQL injection attacks databases through input fields.", lv="L2")

    # ================= Malware types and antivirus software =================
    k.mt("ck-malware-types")
    k.f("The term 'malware' is short for:",
        "Malicious software", ["Malfunctioning software", "Manual software", "Mainframe software"],
        "Malware is any software intentionally designed to damage, disrupt or gain unauthorised access to a system.")
    k.f("Malware that pretends to be useful software to trick a user into installing it, and does not replicate itself, is a:",
        "Trojan horse", ["Worm", "File virus", "Macro virus"],
        "A Trojan hides a harmful payload inside apparently legitimate software. "
        "Unlike viruses and worms, it does not copy itself.")
    k.f("Software that secretly gathers information about a user's activity and sends it to a third party is called:",
        "Spyware", ["Adware", "Firmware", "Shareware"],
        "Spyware covertly monitors activity, such as keystrokes or browsing, and transmits it without consent.",
        trap="Adware mainly displays unwanted advertisements.")
    k.f("Malware that encrypts a victim's files and demands payment for the decryption key is called:",
        "Ransomware", ["Spyware", "Adware", "Rootkit"],
        "Ransomware holds data hostage, typically demanding payment in cryptocurrency. "
        "Offline backups are the main defence.")
    k.f("Antivirus programs commonly identify known malware by matching files against stored:",
        "Signatures", ["Cookies", "Macros", "Pixels"],
        "A signature is a unique byte pattern or hash of known malware. "
        "This is why virus definitions must be updated regularly.", lv="L2")
    k.f("A virus that infects the master boot record and loads into memory before the operating system starts is a:",
        "Boot sector virus", ["Macro virus", "File infector", "Script virus"],
        "Boot sector viruses run during start-up, before the OS and many security tools have loaded.", lv="L2")
    k.o("Consider the following statements:\n"
        "1. A worm can spread across a network on its own, without attaching to a host file.\n"
        "2. A virus needs a host program and usually some user action to spread.\n"
        "3. A Trojan horse automatically replicates itself onto other computers.\n" + S,
        "1 and 2 only", ["1 only", "2 and 3 only", "1, 2 and 3"],
        "Worms are self-propagating standalone programs, while viruses attach to host files and spread when those files are run or shared. "
        "Trojans do not self-replicate, so statement 3 is wrong.")
    k.o("A virus that changes its code each time it infects a new file in order to evade signature-based detection is a:",
        "Polymorphic virus", ["Macro virus", "Boot sector virus", "Logic bomb"],
        "Polymorphic viruses mutate their code, often through varying encryption, so no fixed signature matches every copy. "
        "Heuristic and behaviour-based detection are used against them.")
    k.o("Malware designed to obtain privileged access to a system while concealing its own presence, often by modifying "
        "the operating system, is a:",
        "Rootkit", ["Adware", "Keylogger", "Worm"],
        "A rootkit hides itself and other malicious processes from users and security tools, which makes it hard to detect and remove. "
        "Removal may need booting from clean media or reinstalling the OS.")
    k.o("Which antivirus technique can detect previously unknown malware by examining suspicious code patterns or behaviour?",
        "Heuristic analysis", ["Signature matching", "Quarantining", "Definition updates"],
        "Heuristic analysis looks for traits typical of malware rather than exact matches, so it can catch new variants. "
        "Signature matching only recognises malware already in the definition database.",
        trap="Signatures detect known malware only.")
    k.o("When an antivirus program quarantines a suspicious file, it:",
        "Isolates it so it cannot run", ["Deletes it permanently", "Repairs the infected code", "Sends it to all contacts"],
        "Quarantine moves the file to a protected area where it cannot execute, allowing it to be restored if it proves harmless. "
        "Deletion and repair are separate actions.", lv="L2")
    k.o("A network of compromised computers that an attacker controls remotely, often used to launch distributed "
        "denial-of-service attacks, is called a:",
        "Botnet", ["Honeypot", "Intranet", "Sandbox"],
        "Each infected 'zombie' machine in a botnet follows commands from a command-and-control server. "
        "A honeypot, by contrast, is a decoy system set up by defenders to lure attackers.", lv="L2")
