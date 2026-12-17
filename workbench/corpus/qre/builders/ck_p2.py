"""QRE-CK-A part: Hardware, Peripherals and Storage (input devices, memory, microprocessors and logic,
number systems, ports and interfaces, printers and displays, storage media and compression)."""


def add_all(k):
    # ================= Input devices and pointing hardware =================
    k.mt("ck-input-devices-and-pointing-hardware")
    k.f("Which technology do banks use to read the characters printed at the bottom of a cheque?",
        "MICR", ["OMR", "OCR", "RFID"],
        "MICR (Magnetic Ink Character Recognition) reads characters printed in magnetic ink on cheques. "
        "It lets banks process large volumes of cheques quickly and reliably.",
        trap="OMR reads marks on forms, not magnetic-ink characters.")
    k.f("Which input device is commonly used to evaluate multiple-choice answer sheets in which candidates darken bubbles?",
        "OMR reader", ["MICR reader", "Barcode reader", "Light pen"],
        "An Optical Mark Reader detects the presence or absence of marks in predefined positions on a sheet. "
        "It is widely used for objective examination answer sheets.",
        trap="MICR is for magnetic-ink characters on cheques.")
    k.f("Which of the following is a pointing device?",
        "Trackball", ["Plotter", "Scanner", "Speaker"],
        "A trackball moves the on-screen pointer when the user rotates a ball with the fingers or thumb. "
        "Plotters and speakers are output devices and a scanner is a non-pointing input device.")
    k.f("A pen-shaped input device used to select or draw directly on a display screen is called a",
        "light pen", ["joystick", "digital camera", "touchpad"],
        "A light pen is a light-sensitive pointing device used directly on the screen to select items or draw.",
        trap="A touchpad is used on a separate surface, not on the display itself.")
    k.f("The common keyboard layout called QWERTY is named after",
        "the first six letters of the top row",
        ["the first six letters of the home row", "the first six letters of the bottom row", "the surnames of its six inventors"],
        "QWERTY takes its name from the first six letters at the left of the top row of letter keys.",
        lv="L2")
    k.o("Consider the following statements about input technologies:\n"
        "1. OCR converts printed or typed text in an image into machine-editable text.\n"
        "2. OMR recognises the shape of each handwritten character on a form.\n"
        "3. A barcode reader decodes data held in the pattern of bars and spaces.\n"
        "Which of the statements given above is/are correct?",
        "1 and 3 only", [("1 only", "statement 3 is also correct"),
                         ("2 and 3 only", "OMR detects marks, not character shapes"),
                         ("1, 2 and 3", "statement 2 describes OCR, not OMR")],
        "OCR recognises characters and produces editable text, while OMR only detects whether a marked position is filled. "
        "Barcode readers decode the bar-and-space pattern, so statements 1 and 3 are correct.", lv="L2")
    k.o("Why is MICR preferred over OCR for processing cheques in banks?",
        "It reads reliably despite smudges or overwriting",
        [("It can read any handwriting written on the cheque", "MICR reads only the pre-printed code line"),
         ("It needs no special magnetic ink or font", "MICR requires magnetic ink and a standard font"),
         ("It also verifies the drawer's signature", "signature verification is a separate process")],
        "MICR characters are printed in magnetic ink, so the reader senses their magnetic signal even when pen marks or stamps lie over them. "
        "This makes it more tamper-resistant and accurate for high-volume cheque processing.")
    k.o("The MICR code line on Indian cheques is printed in which standard font?",
        "E-13B", [("CMC-7", "used in some European countries, not India"),
                  ("OCR-A", "an optical font, not a magnetic-ink font"),
                  ("Courier", "an ordinary typewriter font")],
        "Indian cheques use the E-13B MICR font printed with magnetic ink. "
        "CMC-7 is an alternative MICR font used mainly in parts of Europe and Latin America.",
        basis="concept", lv="L3", doubt=(2, "font standard is settled but depends on cheque standard (CTS-2010) adopting E-13B"))
    k.o("Which touchscreen type detects a touch through the change in an electrostatic field caused by a finger?",
        "Capacitive", [("Resistive", "detects pressure joining two conductive layers"),
                       ("Infrared", "detects interruption of a grid of light beams"),
                       ("Surface acoustic wave", "detects absorption of ultrasonic waves")],
        "A capacitive screen senses the change in capacitance when a conductive finger touches it. "
        "This is why an ordinary glove or plastic stylus usually does not work on it.", lv="L2")
    k.o("A graphics tablet (digitiser) used by designers is best described as",
        "an input device that converts pen movements into coordinates",
        [("an output device that prints large engineering drawings", "that describes a plotter"),
         ("a storage device that holds image files", "it does not store files"),
         ("a display device that shows high-resolution images", "it is primarily an input surface")],
        "A graphics tablet senses the position of a stylus on its surface and sends the coordinates to the computer. "
        "It lets users draw or trace drawings with precision.", lv="L2")
    k.o("The computer mouse was invented by",
        "Douglas Engelbart", [("Charles Babbage", "designed the Analytical Engine"),
                              ("Tim Berners-Lee", "invented the World Wide Web"),
                              ("Alan Turing", "proposed the Turing machine")],
        "Douglas Engelbart developed the first mouse at the Stanford Research Institute in the 1960s. "
        "He publicly demonstrated it in 1968.", lv="L2",
        doubt=(1, "the exact year of invention (1963-64) versus demonstration (1968) varies by source"))
    k.o("Which of the following is an example of a biometric input device?",
        "Fingerprint scanner", [("Barcode reader", "reads printed codes, not body traits"),
                                ("Smart card reader", "reads data stored on a card"),
                                ("Magnetic stripe reader", "reads data stored on a card stripe")],
        "A biometric device captures a physical or behavioural characteristic such as a fingerprint, iris or face. "
        "Card and code readers read data from an object, not from the person.", lv="L2")

    # ================= Memory types and the memory hierarchy =================
    k.mt("ck-memory-types-and-the-memory-hierarchy")
    k.f("Which type of memory loses its contents when the power is switched off?",
        "RAM", ["ROM", "Hard disk", "Flash memory"],
        "RAM is volatile memory, so its contents are lost when power is removed. "
        "ROM, hard disks and flash memory retain data without power.")
    k.f("The program that starts the computer when it is switched on (BIOS/firmware) is normally stored in",
        "ROM", ["RAM", "Cache", "Registers"],
        "The BIOS or UEFI firmware is stored in non-volatile memory such as ROM or flash ROM so that it is available at power-on.",
        trap="RAM is empty when the computer is first switched on.")
    k.f("Which of the following is the fastest form of memory in a computer?",
        "CPU registers", ["Cache memory", "Main memory (RAM)", "Hard disk"],
        "Registers are inside the CPU and are the fastest storage locations. "
        "Cache comes next, then RAM, and secondary storage is the slowest.")
    k.f("Cache memory is placed between",
        "the CPU and the main memory", ["the RAM and the hard disk", "the keyboard and the CPU", "the monitor and the CPU"],
        "Cache is a small, fast memory that holds frequently used data and instructions between the CPU and main memory. "
        "It reduces the average time the CPU spends waiting for data.")
    k.f("Which type of ROM can be programmed only once by the user?",
        "PROM", ["EPROM", "EEPROM", "Flash ROM"],
        "PROM (Programmable ROM) is written once with a special programmer and cannot be erased afterwards.",
        trap="EPROM and EEPROM can be erased and rewritten.", lv="L2")
    k.o("Consider the following statements:\n"
        "1. DRAM stores each bit as a charge on a capacitor and must be refreshed periodically.\n"
        "2. SRAM uses flip-flops and is faster than DRAM.\n"
        "3. SRAM is generally used for main memory because it is cheaper per bit.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "statement 2 is also correct"),
                         ("2 and 3 only", "SRAM is costlier per bit, so 3 is wrong"),
                         ("1, 2 and 3", "statement 3 is wrong")],
        "DRAM uses a capacitor per bit and needs refreshing, while SRAM uses flip-flops and needs no refresh. "
        "SRAM is faster but costlier, so it is used for cache and DRAM for main memory.")
    k.o("EPROM and EEPROM differ mainly in",
        "how their contents are erased", [("whether they are volatile", "both are non-volatile"),
                                         ("whether they can be read", "both can be read freely"),
                                         ("whether they hold firmware", "both can hold firmware")],
        "EPROM is erased by exposing the chip to ultraviolet light, whereas EEPROM is erased electrically. "
        "Both are non-volatile.", lv="L2")
    k.o("In a direct-mapped cache,",
        "each block maps to only one cache line",
        [("each block maps to any cache line", "that is fully associative mapping"),
         ("each block maps to any line of a set", "that is set-associative mapping"),
         ("blocks are kept only on the hard disk", "cache holds blocks from main memory")],
        "Direct mapping fixes one cache line for each memory block, usually by block number modulo the number of lines. "
        "Fully associative mapping allows any line, and set-associative mapping allows any line within one set.")
    k.o("The technique that lets a program use more memory than the physical RAM by using part of the disk is called",
        "virtual memory", [("cache memory", "cache is a fast buffer, not disk-backed space"),
                           ("buffer memory", "a buffer is a temporary holding area for transfers"),
                           ("flash memory", "flash is a type of non-volatile chip")],
        "Virtual memory uses disk space (a page file or swap area) as an extension of RAM, with pages moved in and out as needed. "
        "It allows larger programs to run, at the cost of slower access when paging occurs.", lv="L2")
    k.o("Cache memory improves performance mainly because programs tend to access the same and nearby memory locations repeatedly. "
        "This property is called",
        "locality of reference", [("memory interleaving", "spreading addresses across memory banks"),
                                  ("pipelining", "overlapping instruction stages in the CPU"),
                                  ("thrashing", "excessive paging that slows a system")],
        "Locality of reference covers temporal locality (reuse of the same location) and spatial locality (use of nearby locations). "
        "Caches exploit both to achieve high hit ratios.", lv="L4")
    k.o("Arrange the following in increasing order of access speed (slowest first): 1. Cache  2. Magnetic tape  3. RAM  4. Hard disk",
        "2, 4, 3, 1", [("4, 2, 3, 1", "tape is slower than a hard disk"),
                        ("2, 4, 1, 3", "cache is faster than RAM"),
                        ("2, 3, 4, 1", "RAM is faster than a hard disk")],
        "Magnetic tape is sequential and slowest, followed by the hard disk, then RAM, with cache fastest. "
        "Speed rises and capacity per unit cost falls as one moves up the memory hierarchy.")
    k.o("If a CPU finds the requested data in the cache 90 times out of 100 memory accesses, the cache hit ratio is",
        "0.9", [("0.1", "this is the miss ratio"),
                ("9", "a ratio of hits to misses, not hits to accesses"),
                ("0.09", "a decimal-place error")],
        "Hit ratio = hits / total accesses = 90 / 100 = 0.9. "
        "The miss ratio is 1 - 0.9 = 0.1.", lv="L2")

    # ================= Microprocessors, registers and digital logic =================
    k.mt("ck-microprocessors-registers-and-digital-logic")
    k.f("Which part of the CPU performs arithmetic and logical operations?",
        "ALU", ["Control unit", "Cache", "Program counter"],
        "The Arithmetic Logic Unit carries out calculations and logical comparisons. "
        "The control unit directs the flow of instructions and data.")
    k.f("Which register holds the address of the next instruction to be executed?",
        "Program counter", ["Accumulator", "Instruction register", "Memory data register"],
        "The program counter (PC) stores the memory address of the next instruction and is updated after each fetch.",
        trap="The instruction register holds the instruction being executed, not the next address.")
    k.f("Which two logic gates are known as universal gates?",
        "NAND and NOR", ["AND and OR", "XOR and XNOR", "NOT and AND"],
        "Any Boolean function can be built using only NAND gates or only NOR gates, which is why they are called universal.")
    k.f("An AND gate gives an output of 1 only when",
        "all its inputs are 1", ["any one input is 1", "all its inputs are 0", "its inputs differ"],
        "The AND gate outputs 1 only if every input is 1. "
        "An OR gate outputs 1 if any input is 1, and an XOR gate outputs 1 when the inputs differ.")
    k.f("The clock speed of a processor is measured in",
        "hertz", ["bits", "bytes", "pixels"],
        "Clock speed is the number of clock cycles per second, expressed in hertz (for example MHz or GHz).", lv="L1")
    k.o("What is the output of a two-input NAND gate when both inputs are 1?",
        "0", [("1", "this is the NAND output for every other input combination"),
              ("Undefined", "NAND is fully defined for all inputs"),
              ("Same as input", "that describes a buffer")],
        "NAND is NOT of AND, and 1 AND 1 = 1, so NAND gives 0. "
        "For all other input combinations a NAND gate outputs 1.", lv="L2")
    k.o("What is the result of the bitwise XOR of 1100 and 1010?",
        "0110", [("1000", "this is the AND result"),
                 ("1110", "this is the OR result"),
                 ("0001", "not a valid bitwise result here")],
        "XOR gives 1 where the bits differ: 1100 XOR 1010 = 0110. "
        "AND would give 1000 and OR would give 1110.")
    k.o("In a half adder, the sum and carry outputs are produced respectively by which gates?",
        "XOR and AND", [("AND and XOR", "the order is reversed"),
                        ("OR and AND", "OR gives 1 for 1+1, which is a wrong sum bit"),
                        ("XOR and OR", "carry is 1 only when both inputs are 1")],
        "For two bits A and B, the sum is A XOR B and the carry is A AND B. "
        "A full adder adds a third, carry-in, input.")
    k.o("Consider the following statements about CPU registers:\n"
        "1. The Memory Address Register (MAR) holds the address of the location to be read or written.\n"
        "2. The Memory Data Register (MDR) holds the data being transferred to or from memory.\n"
        "3. The accumulator holds intermediate results of ALU operations.\n"
        "Which of the statements given above is/are correct?",
        "1, 2 and 3", [("1 and 2 only", "statement 3 is also correct"),
                       ("2 and 3 only", "statement 1 is also correct"),
                       ("1 only", "statements 2 and 3 are also correct")],
        "The MAR holds the address and the MDR (also called MBR) holds the data for memory transfers. "
        "The accumulator stores operands and results of arithmetic and logic operations.")
    k.o("Which statement correctly distinguishes RISC from CISC processors?",
        "RISC uses fewer, simpler instructions of fixed length",
        [("RISC uses many complex, variable-length instructions", "that describes CISC"),
         ("RISC processors cannot use pipelining", "RISC designs favour pipelining"),
         ("RISC relies mainly on microcode for each instruction", "heavy microcode is typical of CISC")],
        "RISC designs keep a small set of simple, usually fixed-length instructions that execute quickly and pipeline well. "
        "CISC designs offer many complex instructions, often of variable length.")
    k.o("A flip-flop is a basic digital circuit that",
        "stores one bit of data", [("adds two binary numbers", "that is an adder"),
                                   ("selects one of many inputs", "that is a multiplexer"),
                                   ("converts analogue to digital", "that is an ADC")],
        "A flip-flop is a bistable circuit that holds one bit, either 0 or 1, until it is changed. "
        "Registers and SRAM cells are built from flip-flops.", lv="L2")
    k.o("In the instruction cycle, which step comes immediately after the instruction is fetched from memory?",
        "Decode", [("Execute", "execution follows decoding"),
                   ("Store", "results are stored after execution"),
                   ("Fetch again", "the next fetch comes after the cycle completes")],
        "The basic machine cycle is fetch, decode, execute (and store the result). "
        "Decoding lets the control unit work out what operation the instruction asks for.", lv="L2")

    # ================= Number systems and binary arithmetic =================
    k.mt("ck-number-systems-and-binary-arithmetic")
    k.f("What is the binary equivalent of decimal 45?",
        "101101", ["110101", "101011", "100111"],
        "45 = 32 + 8 + 4 + 1, which gives 101101 in binary.")
    k.f("What is the decimal value of hexadecimal 1F?",
        "31", ["25", "15", "32"],
        "1F = 1 x 16 + 15 = 31.", trap="F stands for 15, so 1F is not 25.")
    k.f("What is the decimal value of the binary number 11011?",
        "27", ["25", "29", "23"],
        "11011 = 16 + 8 + 0 + 2 + 1 = 27.")
    k.f("Which of the following is not a valid digit in the octal number system?",
        "8", ["0", "5", "7"],
        "Octal is base 8 and uses only the digits 0 to 7.")
    k.f("What is the sum of the binary numbers 1011 and 0110?",
        "10001", ["1111", "10011", "11001"],
        "1011 (11) + 0110 (6) = 17, which is 10001 in binary.", lv="L2")
    k.f("The hexadecimal number system has a base of",
        "16", ["8", "10", "2"],
        "Hexadecimal uses sixteen symbols: the digits 0 to 9 and the letters A to F for 10 to 15.")
    k.o("What is the 8-bit two's complement representation of -13?",
        "11110011", [("11110010", "this is the one's complement of 13"),
                     ("10001101", "this is sign-magnitude form"),
                     ("00001101", "this is +13")],
        "13 is 00001101; inverting gives 11110010 and adding 1 gives 11110011. "
        "Two's complement is formed by taking the one's complement and adding 1.")
    k.o("What is the Gray code equivalent of the binary number 1011?",
        "1110", [("1101", "bits shifted rather than XORed"),
                 ("1011", "Gray code differs from plain binary"),
                 ("0100", "this is the bitwise complement of 1011")],
        "Keep the most significant bit and XOR each pair of adjacent bits: 1, 1 XOR 0 = 1, 0 XOR 1 = 1, 1 XOR 1 = 0, giving 1110. "
        "In Gray code, successive values differ in only one bit.")
    k.o("What is the BCD (8421) representation of decimal 59?",
        "0101 1001", [("0011 1011", "this is the pure binary of 59"),
                      ("0101 1010", "1010 is not a valid BCD digit"),
                      ("1001 0101", "the digits are reversed")],
        "In BCD each decimal digit is coded separately in four bits: 5 = 0101 and 9 = 1001. "
        "Codes 1010 to 1111 are not used in 8421 BCD.")
    k.o("What range of integers can be represented in 8 bits using two's complement?",
        "-128 to +127", [("-127 to +127", "this is the sign-magnitude or one's complement range"),
                         ("0 to 255", "this is the unsigned range"),
                         ("-128 to +128", "+128 needs nine bits")],
        "An n-bit two's complement number ranges from -2^(n-1) to 2^(n-1) - 1, which is -128 to +127 for 8 bits. "
        "Two's complement has a single zero, which frees one extra negative value.")
    k.o("Hexadecimal A5 is equal to which octal number?",
        "245", [("165", "this is the decimal value"),
                ("225", "a grouping error"),
                ("515", "groups of three bits taken from the left")],
        "A5 = 1010 0101 in binary; grouping in threes from the right gives 010 100 101 = 245 in octal. "
        "Its decimal value is 165.")
    k.o("What is the decimal value of the binary fraction 0.101?",
        "0.625", [("0.5", "ignores the third bit"),
                  ("0.101", "treats binary as decimal"),
                  ("0.75", "treats the bits as 0.11")],
        "0.101 = 1/2 + 0/4 + 1/8 = 0.5 + 0.125 = 0.625.", lv="L2")

    # ================= Ports, connectors and expansion interfaces =================
    k.mt("ck-ports-connectors-and-expansion-interfaces")
    k.f("What does USB stand for?",
        "Universal Serial Bus", ["Universal System Bus", "Unified Serial Bus", "Universal Storage Bus"],
        "USB stands for Universal Serial Bus, a standard interface for connecting peripherals.",
        basis="USB specification")
    k.f("What does HDMI stand for?",
        "High-Definition Multimedia Interface",
        ["High-Density Media Interface", "High-Definition Media Input", "Hybrid Digital Multimedia Interface"],
        "HDMI stands for High-Definition Multimedia Interface, used to carry digital video and audio over one cable.",
        basis="HDMI specification")
    k.f("Which connector is normally used for a wired Ethernet network cable?",
        "RJ45", ["RJ11", "VGA", "PS/2"],
        "RJ45 is the eight-pin modular connector used on Ethernet cables. "
        "RJ11 is the smaller connector used for telephone lines.")
    k.f("The round PS/2 port was mainly used to connect",
        "a keyboard or mouse", ["a printer", "a monitor", "an external hard disk"],
        "PS/2 ports were designed for keyboards and mice and have largely been replaced by USB.")
    k.f("The VGA port on a computer is used to connect",
        "a monitor", ["a printer", "a modem", "a microphone"],
        "VGA (Video Graphics Array) is a 15-pin connector that carries analogue video signals to a display.")
    k.o("Consider the following statements:\n"
        "1. HDMI carries digital video and audio over a single cable.\n"
        "2. VGA carries analogue video and does not carry audio.\n"
        "3. DVI is mainly used to carry audio signals to speakers.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "statement 2 is also correct"),
                         ("2 and 3 only", "DVI is a video interface"),
                         ("1, 2 and 3", "statement 3 is wrong")],
        "HDMI combines digital video and audio, while VGA carries only analogue video. "
        "DVI (Digital Visual Interface) is a video interface, not an audio interface.", lv="L2")
    k.o("The main difference between a serial port and a parallel port is that a serial port",
        "sends data one bit at a time", [("sends several bits at once", "that describes a parallel port"),
                                         ("cannot connect any devices", "serial ports connect many devices"),
                                         ("carries only video signals", "serial ports carry general data")],
        "A serial interface transmits bits one after another on a single data line, while a parallel interface sends several bits simultaneously on separate lines. "
        "Parallel ports were traditionally used for printers.", lv="L2")
    k.o("The ability to connect or disconnect a USB device without switching off the computer is called",
        "hot swapping", [("booting", "starting up the computer"),
                         ("daisy chaining", "linking devices one after another"),
                         ("multiplexing", "sharing one channel among signals")],
        "USB supports hot swapping (hot plugging), so devices can be attached or removed while the system runs. "
        "Combined with automatic detection, this is part of its plug-and-play design.", basis="USB specification", lv="L2")
    k.o("Which interface is commonly used to connect internal hard disks and SSDs to the motherboard?",
        "SATA", [("HDMI", "a display interface"),
                 ("RJ45", "a network connector"),
                 ("PS/2", "a keyboard and mouse port")],
        "SATA (Serial ATA) is the standard serial interface for internal storage drives. "
        "It replaced the older parallel ATA (PATA/IDE) ribbon cables.", lv="L2")
    k.o("Which expansion slot standard is typically used on modern motherboards for graphics cards?",
        "PCI Express", [("ISA", "an obsolete expansion bus"),
                        ("PS/2", "a keyboard and mouse port"),
                        ("VGA", "a video output connector, not a slot")],
        "PCI Express (PCIe) is a high-speed serial expansion bus used for graphics cards and other add-in cards. "
        "It succeeded the older PCI and AGP slots.", lv="L3")
    k.o("Which feature distinguishes the USB Type-C connector from the older Type-A connector?",
        "It is reversible", [("It is a parallel connector", "USB is a serial interface"),
                             ("It carries only power", "Type-C carries data and power"),
                             ("It is used only for audio", "it carries general data")],
        "A USB Type-C plug is symmetrical and can be inserted either way up. "
        "Type-C is a connector shape, while data speed depends on the USB version it supports.",
        basis="USB specification", lv="L3")
    k.o("An RJ11 connector is mainly used for",
        "telephone lines", [("Ethernet LAN cables", "that is RJ45"),
                            ("monitor cables", "that is VGA or HDMI"),
                            ("printer cables", "printers use USB or parallel ports")],
        "RJ11 is a small modular connector, typically used for telephone and dial-up modem lines. "
        "It is narrower than the RJ45 Ethernet connector.", lv="L2")

    # ================= Printers, printing metrics and display hardware =================
    k.mt("ck-printers-printing-metrics-and-display-hardware")
    k.f("Which of the following is an impact printer?",
        "Dot matrix printer", ["Laser printer", "Inkjet printer", "Thermal printer"],
        "A dot matrix printer forms characters by striking pins against an inked ribbon, so it is an impact printer. "
        "Laser, inkjet and thermal printers are non-impact printers.")
    k.f("A laser printer uses which material to form the image on paper?",
        "Toner", ["Ink ribbon", "Liquid ink cartridge", "Wax crayon"],
        "A laser printer fuses toner powder onto paper using heat. "
        "Inkjet printers spray liquid ink and dot matrix printers use a ribbon.")
    k.f("Which output device is used to produce large engineering drawings and maps?",
        "Plotter", ["Scanner", "Projector", "Light pen"],
        "A plotter draws vector graphics such as maps, blueprints and architectural drawings on large sheets.")
    k.f("The smallest single point that makes up an image on a display screen is called a",
        "pixel", ["bit", "byte", "dot pitch"],
        "Pixel is short for picture element, the smallest addressable point of a displayed image.")
    k.f("What does CRT stand for in the context of monitors?",
        "Cathode Ray Tube", ["Colour Ray Tube", "Cathode Resolution Technology", "Central Ray Terminal"],
        "CRT stands for Cathode Ray Tube, the technology used in older bulky monitors and televisions.")
    k.o("Match the printing metric with what it usually measures:\n"
        "1. DPI   2. PPM   3. CPS\n"
        "a. speed of page printers  b. speed of character printers such as dot matrix  c. print resolution",
        "1-c, 2-a, 3-b", [("1-a, 2-c, 3-b", "DPI is resolution, not speed"),
                          ("1-c, 2-b, 3-a", "PPM is for page printers"),
                          ("1-b, 2-a, 3-c", "CPS is a speed measure")],
        "DPI (dots per inch) measures resolution, PPM (pages per minute) measures the speed of page printers such as laser printers, and CPS (characters per second) measures character printers. "
        "Line printers are rated in lines per minute (LPM).")
    k.o("Consider the following statements:\n"
        "1. An LCD panel needs a backlight to be visible.\n"
        "2. Each OLED pixel emits its own light.\n"
        "3. A CRT monitor is thinner and lighter than an LCD monitor of the same screen size.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "statement 2 is also correct"),
                         ("2 and 3 only", "CRTs are bulkier, so 3 is wrong"),
                         ("1, 2 and 3", "statement 3 is wrong")],
        "Liquid crystals do not emit light, so LCDs need a backlight, whereas OLED pixels are self-emissive. "
        "CRT monitors are deep and heavy compared with flat panels.")
    k.o("Display screens produce colours by combining which primary colours?",
        "Red, green and blue", [("Cyan, magenta and yellow", "the subtractive model used in printing"),
                                ("Red, yellow and blue", "the traditional painters' model"),
                                ("Black, white and grey", "these are not primary colours")],
        "Screens use the additive RGB model, in which light of the three primaries is mixed. "
        "Printers use the subtractive CMYK model with inks.", lv="L2")
    k.o("The refresh rate of a monitor refers to",
        "times per second the image is redrawn",
        [("the number of pixels across the screen", "that is horizontal resolution"),
         ("the ratio of screen width to height", "that is aspect ratio"),
         ("the distance between adjacent pixels", "that is dot or pixel pitch")],
        "Refresh rate is the number of times per second the display redraws the image, measured in hertz. "
        "A higher refresh rate gives smoother motion.", lv="L2")
    k.o("Which printer type is best suited to printing multi-part carbon copy forms in a single pass?",
        "Dot matrix", [("Laser", "a non-impact printer cannot press through copies"),
                       ("Inkjet", "a non-impact printer cannot press through copies"),
                       ("Thermal", "needs heat-sensitive paper and does not strike")],
        "Only impact printers press through several layers of paper, so a dot matrix printer can produce carbon copies in one pass. "
        "This is why it is still used for multi-part forms and passbook printing.")
    k.o("A thermal printer, often used for ATM and point-of-sale receipts, produces print by",
        "heating special heat-sensitive paper",
        [("striking pins against an ink ribbon", "that is a dot matrix printer"),
         ("spraying droplets of liquid ink", "that is an inkjet printer"),
         ("fusing toner with a laser drum", "that is a laser printer")],
        "Direct thermal printers apply heat to chemically treated paper, which darkens where heated. "
        "They need no ink or toner, which suits receipt printing.", lv="L2")
    k.o("A monitor with a resolution of 1920 x 1080 has approximately how many pixels in total?",
        "2.07 million", [("1.92 million", "counts only the width multiplied by 1000"),
                         ("3 million", "an overestimate"),
                         ("2.70 million", "digits transposed in the product")],
        "Total pixels = 1920 x 1080 = 2,073,600, which is about 2.07 million. "
        "Resolution is stated as horizontal by vertical pixels.", lv="L2")

    # ================= Storage media, capacity and compression =================
    k.mt("ck-storage-media-capacity-and-compression")
    k.f("How many bits make up one byte?",
        "8", ["4", "16", "10"],
        "A byte is a group of 8 bits. "
        "Half a byte (4 bits) is called a nibble.")
    k.f("In the traditional binary convention, 1 kilobyte is equal to",
        "1024 bytes", ["1000 bytes", "1024 bits", "1000 bits"],
        "In the traditional binary convention 1 KB = 2^10 = 1024 bytes. "
        "The IEC standard names this unit the kibibyte (KiB) and uses kB for 1000 bytes.",
        basis="IEC binary prefixes", doubt=(2, "KB vs KiB: under SI/IEC usage 1 kB = 1000 bytes; the key follows the traditional exam convention"))
    k.f("A standard CD-ROM can store approximately",
        "700 MB", ["4.7 GB", "1.44 MB", "25 GB"],
        "A standard 80-minute CD holds about 700 MB. "
        "4.7 GB is a single-layer DVD and 1.44 MB is a 3.5-inch floppy disk.",
        doubt=(1, "older 74-minute CDs hold about 650 MB"))
    k.f("A pen drive stores data using",
        "flash memory", ["magnetic tape", "optical discs", "DRAM chips"],
        "USB pen drives use non-volatile flash memory, which has no moving parts and keeps data without power.")
    k.f("Which of the following is an optical storage medium?",
        "DVD", ["Hard disk", "Pen drive", "Magnetic tape"],
        "DVDs, CDs and Blu-ray discs are read with a laser, so they are optical media. "
        "Hard disks and tapes are magnetic and pen drives use flash memory.")
    k.f("Which of the following is the largest unit of storage?",
        "Terabyte", ["Gigabyte", "Megabyte", "Kilobyte"],
        "The order is kilobyte < megabyte < gigabyte < terabyte, each step being 1024 times the previous in the binary convention.")
    k.o("Consider the following statements about compression:\n"
        "1. Lossless compression allows the original data to be reconstructed exactly.\n"
        "2. JPEG normally uses lossy compression.\n"
        "3. ZIP archives use lossy compression.\n"
        "Which of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "statement 2 is also correct"),
                         ("2 and 3 only", "ZIP is lossless"),
                         ("1, 2 and 3", "statement 3 is wrong")],
        "Lossless methods such as ZIP and PNG restore the exact original data. "
        "Lossy methods such as JPEG and MP3 discard some detail to achieve smaller files.")
    k.o("Which RAID level stripes data across disks without any redundancy?",
        "RAID 0", [("RAID 1", "mirrors data on two disks"),
                   ("RAID 5", "stripes data with distributed parity"),
                   ("RAID 6", "stripes data with double parity")],
        "RAID 0 splits data across disks for speed but offers no fault tolerance, so one disk failure loses data. "
        "RAID 1 mirrors data and RAID 5 adds distributed parity.", basis="concept")
    k.o("RAID 5 can survive the failure of how many disks in the array without data loss?",
        "One", [("None", "that describes RAID 0"),
                ("Two", "that describes RAID 6"),
                ("All but one", "parity does not cover multiple failures")],
        "RAID 5 stores parity distributed across all disks, which allows the data on any one failed disk to be rebuilt. "
        "A second failure before rebuilding completes leads to data loss.", lv="L4",
        doubt=(1, "conceptual; ignores rebuild-time unrecoverable read errors"))
    k.o("Magnetic tape is mainly used for backup and archiving because it",
        "is cheap per byte but sequential",
        [("gives the fastest random access", "tape access is sequential and slow"),
         ("is volatile and erases itself", "tape is non-volatile"),
         ("is built into the CPU", "tape is an external medium")],
        "Tape stores large volumes cheaply, but data must be read in sequence, so access is slow. "
        "This makes it suitable for backups rather than everyday use.", lv="L2")
    k.o("On a hard disk, the time taken for the read/write head to move to the required track is called",
        "seek time", [("rotational latency", "waiting for the sector to rotate under the head"),
                      ("transfer time", "time to move the data once positioned"),
                      ("access time", "the total of seek, latency and transfer")],
        "Seek time is the head movement to the correct track, after which rotational latency is the wait for the sector. "
        "Access time combines these delays with the transfer time.")
    k.o("Blu-ray discs hold more data than DVDs mainly because they use",
        "a shorter-wavelength laser", [("a longer-wavelength laser", "a longer wavelength gives larger pits"),
                                       ("magnetic recording", "Blu-ray is optical"),
                                       ("a larger disc diameter", "both are 12 cm discs")],
        "Blu-ray uses a blue-violet laser of about 405 nm, shorter than the red laser of a DVD, so pits and tracks can be packed more densely. "
        "This allows much higher capacity on a disc of the same size.", lv="L3",
        doubt=(1, "wavelength figure (405 nm) and equal 12 cm diameter are standard but cited from memory"))
