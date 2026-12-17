"""QRE-CK-A part: Networking and the Internet (email, protocols, topologies, network types, devices, OSI and IP addressing, browsers)."""


def add_all(k):
    # ================= Email fields and conventions =================
    k.mt("ck-email-fields-and-conventions")
    k.f("In email, what does the abbreviation BCC stand for?",
        "Blind Carbon Copy", ["Basic Carbon Copy", "Blind Central Copy", "Bulk Carbon Copy"],
        "BCC stands for Blind Carbon Copy. Addresses placed in this field receive the message without being shown to the other recipients.",
        trap="Do not expand the 'B' as 'Bulk' or 'Basic'; it is 'Blind'.")
    k.f("A manager wants to send a circular to fifty customers without revealing their addresses to one another. Which field should hold the customer addresses?",
        "BCC", ["CC", "To", "Subject"],
        "Recipients in the BCC field are hidden from all other recipients. Addresses in To or CC are visible to everyone who receives the message.",
        trap="CC also sends a copy, but CC addresses are visible to all recipients.")
    k.f("An email that has been written and saved but not yet sent is normally stored in which folder?",
        "Drafts", ["Inbox", "Sent", "Spam"],
        "The Drafts folder keeps messages that have been composed and saved but not sent. They can be opened, edited and sent later.",
        trap="Sent holds copies of messages already sent, not unsent ones.")
    k.f("Unsolicited bulk email, usually commercial and sent to many recipients at once, is commonly called:",
        "Spam", ["Draft", "Archive", "Thread"],
        "Spam is unsolicited bulk email. Mail services filter such messages into a Spam or Junk folder.",
        trap="An archive is a deliberate store of wanted mail, not unwanted mail.")
    k.f("In an email client, which folder temporarily holds outgoing messages that are waiting to be sent?",
        "Outbox", ["Inbox", "Drafts", "Trash"],
        "The Outbox holds messages queued for sending, for example while the computer is offline. Once delivered to the mail server they move to Sent.",
        trap="Drafts are messages the user has not yet tried to send; Outbox messages are already queued.")
    k.f("A file such as a PDF or spreadsheet sent along with an email message is called a(n):",
        "Attachment", ["Signature", "Header", "Subject"],
        "An attachment is a file sent together with an email message. Email clients usually show it with a paper-clip icon.",
        trap="A signature is text added at the end of the message body, not a separate file.")
    k.o("Consider the following statements about email recipients:\n1. Recipients in the To field can see the addresses in the CC field.\n2. Recipients in the To field can see the addresses in the BCC field.\n3. When a To recipient clicks 'Reply All', the hidden BCC recipients do not receive the reply.\nWhich of the statements given above is/are correct?",
        "1 and 3 only", [("1 and 2 only", "BCC addresses are never shown to other recipients."),
                         ("2 and 3 only", "Statement 2 is false."),
                         ("1, 2 and 3", "Statement 2 is false.")],
        "CC addresses are visible to every recipient, while BCC addresses are hidden from all of them. Because other recipients never see the BCC list, 'Reply All' cannot include those addresses.",
        lv="L2", trap="Assuming 'Reply All' reaches every original recipient, including BCC.")
    k.o("In the email address 'ravi.kumar@bankmail.co.in', the part after the '@' symbol identifies the:",
        "Domain of the mail server", [("User name of the account", "The user name is the part before '@'."),
                                      ("Password of the account", "Passwords never form part of an address."),
                                      ("Subject of the message", "The subject is a separate field.")],
        "An email address has a local part (user name) before '@' and a domain name after it. The domain tells the sending server where to deliver the message.",
        lv="L2", trap="Reading the whole address as a user name.")
    k.o("A customer received an email with a loan document attached and wants a colleague to receive both the message and the attached document. Which action is most appropriate?",
        "Forward", [("Reply", "A reply normally does not carry the original attachment."),
                    ("Reply All", "This answers the original sender and recipients, not a new person."),
                    ("Archive", "Archiving only files the message away.")],
        "Forwarding sends an existing message, including its attachments, to a new recipient. Reply and Reply All are addressed to the original sender (and recipients) and usually drop attachments.",
        trap="Choosing Reply All, which does not add the colleague and usually drops the attachment.")
    k.o("An officer sets up a block of text containing her name, designation, branch and phone number that is added automatically at the end of every outgoing message. This block is called the email:",
        "Signature", [("Header", "Headers carry routing data such as sender, date and subject."),
                      ("Footnote", "Not an email-client feature name."),
                      ("Subject line", "The subject summarises the message and appears at the top.")],
        "An email signature is a predefined text block appended automatically to outgoing messages. It usually carries the sender's name, role and contact details.",
        lv="L2", trap="Confusing the signature with the header, which is metadata.")
    k.o("By common business-email convention, a person who should be kept informed of a message but is not expected to act on it is placed in which field?",
        "CC", [("To", "To is for the primary recipients expected to act or respond."),
               ("BCC", "BCC hides the recipient; it is used for privacy, not for courtesy copies."),
               ("Subject", "Subject is not an address field.")],
        "The To field is for primary recipients, while CC is used for people who are copied for information. BCC is reserved for cases where a recipient's address should stay hidden.",
        trap="Using BCC for ordinary information copies, which hides the copy from others.")
    k.o("Consider the following statements about email folders:\n1. The Spam folder is also called the Junk folder in many email clients.\n2. The Sent folder keeps copies of messages that have been sent.\n3. Messages in the Drafts folder are delivered automatically after a fixed period.\nWhich of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "Statement 2 is also correct."),
                         ("2 and 3 only", "Statement 3 is false; drafts are never sent automatically."),
                         ("1, 2 and 3", "Statement 3 is false.")],
        "Spam and Junk are two names for the folder of filtered unwanted mail, and Sent holds copies of sent messages. A draft is sent only when the user chooses to send it.",
        doubt=(1, "folder naming varies by client; 'many clients' wording relied on"))

    # ================= Internet protocols and addressing =================
    k.mt("ck-internet-protocols-and-addressing")
    k.f("What is the main function of the Domain Name System (DNS)?",
        "Mapping domain names to IP addresses", ["Assigning IP addresses to new devices",
                                                       "Encrypting all web traffic end to end",
                                                       "Transferring files between two computers"],
        "DNS resolves human-readable names such as www.example.com into the numerical IP addresses computers use. It works like a directory for the internet.",
        trap="Automatic assignment of IP addresses is DHCP's job, not DNS's.")
    k.f("What is the full form of HTTP?",
        "HyperText Transfer Protocol", ["HyperText Transmission Process", "High Transfer Text Protocol",
                                        "HyperText Terminal Protocol"],
        "HTTP stands for HyperText Transfer Protocol. It is the protocol used to request and deliver web pages.",
        trap="'Transfer', not 'Transmission'.")
    k.f("Which protocol is used to send outgoing email from a client to a mail server?",
        "SMTP", ["POP3", "IMAP", "FTP"],
        "SMTP (Simple Mail Transfer Protocol) sends and relays outgoing email. POP3 and IMAP are used to retrieve mail from a server.",
        basis="RFC 5321 (SMTP)", trap="POP3 and IMAP retrieve mail; they do not send it.")
    k.f("What is the default port number for HTTPS?",
        "443", ["80", "21", "25"],
        "HTTPS uses port 443 by default. Plain HTTP uses port 80.",
        trap="Port 80 is for unencrypted HTTP.")
    k.f("Which protocol automatically assigns IP addresses to devices when they join a network?",
        "DHCP", ["DNS", "SMTP", "HTTP"],
        "DHCP (Dynamic Host Configuration Protocol) automatically gives a device an IP address and related settings. This removes the need for manual configuration on each device.",
        trap="DNS resolves names; it does not hand out addresses.")
    k.f("Which protocol is primarily designed for transferring files between a client and a server?",
        "FTP", ["SMTP", "DNS", "DHCP"],
        "FTP (File Transfer Protocol) is used to upload and download files between computers. It is one of the oldest internet application protocols.",
        trap="SMTP moves email, not general files.")
    k.o("Consider the following statements:\n1. TCP is connection-oriented and delivers data reliably and in order.\n2. UDP sends data without a connection handshake and has lower overhead than TCP.\n3. UDP retransmits lost packets automatically.\nWhich of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "Statement 2 is also correct."),
                         ("2 and 3 only", "Statement 3 is false; UDP has no retransmission."),
                         ("1, 2 and 3", "Statement 3 is false.")],
        "TCP sets up a connection and guarantees ordered, reliable delivery through acknowledgements and retransmission. UDP is connectionless and does not retransmit lost data, which keeps its overhead low.",
        lv="L2", trap="Assuming every transport protocol retransmits lost data.")
    k.o("An IPv6 address is how many bits long?",
        "128", [("32", "That is the length of an IPv4 address."),
                ("64", "64 bits is only the usual interface-identifier half."),
                ("256", "No IP version uses 256-bit addresses.")],
        "An IPv6 address is 128 bits long, written as eight groups of hexadecimal digits. This vastly expands the address space compared with 32-bit IPv4.",
        basis="RFC 8200 (IPv6)", lv="L2", trap="Mixing up the IPv4 length (32 bits) with IPv6.")
    k.o("Consider the following statements about email retrieval protocols:\n1. IMAP keeps messages on the server so that the same mailbox can be viewed from several devices.\n2. POP3 typically downloads messages to one device and may delete them from the server.\n3. The default port for POP3 is 143.\nWhich of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "Statement 2 is also correct."),
                         ("2 and 3 only", "Statement 3 is false."),
                         ("1, 2 and 3", "Statement 3 is false; 143 is the IMAP port.")],
        "IMAP synchronises a server-side mailbox across devices, while POP3 traditionally downloads mail to a single device. POP3 uses port 110 and IMAP uses port 143.",
        doubt=(1, "POP3 deletion behaviour is configurable; 'typically ... may delete' wording relied on"))
    k.o("Which application protocol uses port 53 by default?",
        "DNS", [("SMTP", "SMTP uses port 25."),
                ("POP3", "POP3 uses port 110."),
                ("HTTP", "HTTP uses port 80.")],
        "DNS queries are served on port 53. Other well-known ports include 25 for SMTP, 80 for HTTP and 110 for POP3.",
        lv="L2", trap="Confusing well-known port numbers of different protocols.")
    k.o("A bank's video-conferencing service needs low delay and can tolerate the occasional lost packet. Which transport protocol is generally better suited to carry the live audio and video?",
        "UDP", [("TCP", "Retransmission and ordering add delay that hurts live media."),
                ("FTP", "FTP is an application protocol for files."),
                ("SMTP", "SMTP is for email.")],
        "UDP avoids connection set-up and retransmission, so it keeps delay low for real-time media. A late retransmitted packet is of little use in a live call, so TCP's reliability is less valuable there.",
        trap="Choosing TCP because it is 'more reliable', ignoring the cost in delay.")
    k.o("In FTP, port 21 is used for which purpose?",
        "The control connection for commands", [("The data connection for file contents", "Port 20 is used for active-mode data."),
                                                 ("Encrypting the transferred files", "Plain FTP has no encryption."),
                                                 ("Resolving the server's domain name", "Name resolution is DNS on port 53.")],
        "FTP uses separate connections: port 21 carries the control channel (commands and replies). In active mode, file data travels over port 20.",
        lv="L3", doubt=(1, "port 20 applies to active mode; passive mode uses negotiated ports"),
        trap="Assuming one FTP port carries both commands and data.")

    # ================= Network topologies =================
    k.mt("ck-network-topologies")
    k.f("In which network topology are all devices connected to a single common cable called the backbone?",
        "Bus", ["Star", "Ring", "Mesh"],
        "In a bus topology every device shares one backbone cable. A break in that cable can disrupt the whole network.",
        trap="In a star, devices connect to a central device, not to a shared cable.")
    k.f("In which topology is every device connected to a central hub or switch?",
        "Star", ["Bus", "Ring", "Mesh"],
        "A star topology links each device to a central hub or switch. All traffic between devices passes through that central point.",
        trap="A bus uses a shared cable rather than a central device.")
    k.f("A topology in which every device has a direct link to every other device is called:",
        "Full mesh", ["Star", "Bus", "Tree"],
        "In a full mesh every node is directly connected to every other node. This gives many alternative paths and high fault tolerance.",
        trap="A star links devices only to the centre, not to each other.")
    k.f("In which topology is each device connected to exactly two neighbours, forming a closed loop?",
        "Ring", ["Bus", "Star", "Tree"],
        "A ring topology connects devices in a closed loop. Data passes from node to node around the ring until it reaches its destination.",
        trap="A bus is an open line with two ends, not a closed loop.")
    k.f("A hierarchical topology in which several star networks are linked to a main backbone is called:",
        "Tree", ["Ring", "Mesh", "Bus"],
        "A tree topology arranges star-connected groups in a hierarchy joined by a backbone. It is common in large organisations spread over several floors or buildings.",
        trap="Calling it a plain star, which has only one central device.")
    k.f("A network that combines two or more different topologies, such as star and ring, is called a:",
        "Hybrid topology", ["Mesh topology", "Bus topology", "Ring topology"],
        "A hybrid topology mixes two or more basic topologies. Large real-world networks are usually hybrids.",
        trap="Mesh refers to many point-to-point links, not a mix of topologies.")
    k.o("How many dedicated point-to-point links are needed to connect 6 devices in a full mesh topology?",
        "15", [("12", "Not given by n(n-1)/2 for n = 6."),
               ("30", "This counts each link twice: n(n-1)."),
               ("36", "This is n squared.")],
        "A full mesh of n devices needs n(n-1)/2 links. For 6 devices this is 6 x 5 / 2 = 15.",
        lv="L2", trap="Forgetting to divide by 2 and answering 30.")
    k.o("Consider the following statements about a star topology:\n1. If the central device fails, the whole network stops working.\n2. If the cable to one computer fails, only that computer loses connectivity.\n3. A star topology requires no central device.\nWhich of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "Statement 2 is also correct."),
                         ("2 and 3 only", "Statement 3 is false; a star needs a hub or switch."),
                         ("1, 2 and 3", "Statement 3 is false.")],
        "A star depends on its central hub or switch, which is a single point of failure. A fault in one spoke cable isolates only that device.",
        lv="L2", trap="Treating a failed spoke cable as a whole-network failure.")
    k.o("In a bus topology, why are terminators fitted at both ends of the backbone cable?",
        "To stop signal reflection", [("To boost the signal strength", "Boosting is done by repeaters."),
                                                     ("To assign addresses to devices", "Addressing is not a cabling function."),
                                                     ("To encrypt the data on the cable", "Terminators do no encryption.")],
        "Terminators absorb the signal at the ends of the bus so it does not bounce back. Reflected signals would otherwise collide with new transmissions.",
        trap="Thinking terminators amplify the signal.")
    k.o("Token passing as a method of controlling access to the medium is most closely associated with which topology?",
        "Ring", [("Bus", "Classic Ethernet bus used CSMA/CD, not tokens."),
                 ("Star", "A star relies on the central device, not a circulating token."),
                 ("Mesh", "Mesh uses dedicated links, so no shared token is needed.")],
        "In a Token Ring network a special frame called a token circulates around the ring, and only the holder may transmit. This avoids collisions on the shared medium.",
        basis="IEEE 802.5 (Token Ring)", doubt=(1, "token passing was also used on token bus (IEEE 802.4); ring is the standard exam answer"),
        trap="Choosing bus because classic Ethernet shared a medium.")
    k.o("In a full mesh network of 8 devices, how many network ports does each device need for its direct links?",
        "7", [("8", "A device does not link to itself."),
              ("28", "28 is the total number of links, not ports per device."),
              ("56", "56 is n(n-1), double-counting links.")],
        "Each device in a full mesh links to every other device, so it needs n-1 ports. With 8 devices, each needs 7 ports.",
        lv="L3", trap="Confusing ports per device (n-1) with total links n(n-1)/2.")
    k.o("Consider the following statements:\n1. A mesh topology offers high redundancy because there are multiple paths between nodes.\n2. A bus topology generally needs more cable than a star topology for the same devices.\n3. Faults are easier to isolate in a star topology than in a bus topology.\nWhich of the statements given above is/are correct?",
        "1 and 3 only", [("1 only", "Statement 3 is also correct."),
                         ("2 and 3 only", "Statement 2 is false; bus usually needs the least cable."),
                         ("1, 2 and 3", "Statement 2 is false.")],
        "Mesh networks are redundant because traffic can take alternative paths. A bus generally uses less cable than a star, but a fault on its shared cable is harder to locate than a fault on one star spoke.",
        doubt=(2, "cable length comparison is a textbook generalisation and depends on physical layout"))

    # ================= Network types and scale =================
    k.mt("ck-network-types-and-scale")
    k.f("What is the full form of LAN?",
        "Local Area Network", ["Large Area Network", "Linked Access Network", "Local Access Node"],
        "LAN stands for Local Area Network. It connects devices within a limited area such as an office or a branch.",
        trap="'Local', not 'Large'.")
    k.f("A network that spans a city or a large campus, larger than a LAN but smaller than a WAN, is called a:",
        "MAN", ["PAN", "LAN", "SAN"],
        "A Metropolitan Area Network (MAN) covers a city or similar area. It sits between LAN and WAN in geographic scale.",
        trap="SAN is a storage area network, not a city-wide network.")
    k.f("The internet is the largest example of which type of network?",
        "WAN", ["LAN", "MAN", "PAN"],
        "The internet links networks across countries and continents, making it the largest Wide Area Network. WANs cover very large geographic areas.",
        trap="MAN covers a city, not the globe.")
    k.f("A mobile phone connected to wireless earbuds through Bluetooth forms which type of network?",
        "PAN", ["LAN", "MAN", "WAN"],
        "A Personal Area Network (PAN) connects devices around one person, typically within a few metres. Bluetooth links are a common example.",
        trap="A LAN covers a building or office, not one person's devices.")
    k.f("Wi-Fi wireless LANs are based on which family of standards?",
        "IEEE 802.11", ["IEEE 802.3", "IEEE 802.5", "IEEE 802.15.1"],
        "Wi-Fi is built on the IEEE 802.11 family of wireless LAN standards. Wired Ethernet is IEEE 802.3.",
        basis="IEEE 802.11", lv="L2", trap="IEEE 802.3 is wired Ethernet, not Wi-Fi.")
    k.f("A private network that uses internet technologies but is accessible only to an organisation's own staff is called a(n):",
        "Intranet", ["Extranet", "Internet", "Ethernet"],
        "An intranet is a private network inside an organisation that uses web and internet technologies. Access is restricted to authorised employees.",
        trap="An extranet also opens access to selected outsiders.")
    k.o("A bank allows selected vendors and partner agencies to log into part of its private network to update shared records. Such a network is best described as a(n):",
        "Extranet", [("Intranet", "An intranet is for internal staff only."),
                     ("Internet", "The internet is public, not restricted to partners."),
                     ("PAN", "A PAN covers one person's devices.")],
        "An extranet extends part of an organisation's private network to authorised outsiders such as suppliers or partners. An intranet is limited to internal users.",
        lv="L2", trap="Calling it an intranet because it is still private.")
    k.o("Which of the following arranges network types in increasing order of geographic coverage?",
        "PAN, LAN, MAN, WAN", [("LAN, PAN, MAN, WAN", "A PAN is smaller than a LAN."),
                               ("PAN, MAN, LAN, WAN", "A MAN is larger than a LAN."),
                               ("LAN, MAN, PAN, WAN", "A PAN is the smallest.")],
        "A PAN covers one person, a LAN a building or campus, a MAN a city and a WAN a country or the world. Coverage therefore rises from PAN to WAN.",
        lv="L2", trap="Placing PAN above LAN.")
    k.o("Consider the following statements:\n1. A LAN is usually owned and managed by a single organisation.\n2. WANs often rely on leased lines or links from telecom carriers.\n3. LANs generally offer lower data rates than WANs.\nWhich of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "Statement 2 is also correct."),
                         ("2 and 3 only", "Statement 3 is false; LANs are usually faster."),
                         ("1, 2 and 3", "Statement 3 is false.")],
        "A LAN is typically privately owned and, being short-range, usually offers higher data rates than a WAN. WANs commonly use carrier-provided or leased links to span long distances.",
        doubt=(2, "speed comparison is a textbook generalisation; high-capacity WAN links exist"))
    k.o("In which network model does every computer act both as a client and as a server, sharing resources directly without a dedicated server?",
        "Peer-to-peer", [("Client-server", "Client-server relies on dedicated servers."),
                         ("Mainframe", "A mainframe model centralises processing."),
                         ("Thin client", "Thin clients depend on a central server.")],
        "In a peer-to-peer network each node can both request and provide resources. In the client-server model, dedicated servers provide services to clients.",
        lv="L2", trap="Picking client-server because every node is a 'client'.")
    k.o("A bank employee working from home needs secure access to the bank's internal systems over the public internet. Which technology creates an encrypted tunnel for this purpose?",
        "VPN", [("Proxy cache", "Caching speeds up web access; it does not tunnel securely."),
                ("Intranet", "The intranet is the destination, not the secure link."),
                ("Hub", "A hub is a physical device that repeats signals.")],
        "A Virtual Private Network (VPN) builds an encrypted tunnel across a public network. Remote users can then reach internal resources as if they were on the private network.",
        trap="Choosing intranet, which is what the user wants to reach, not how.")
    k.o("Wired Ethernet LANs are defined by which IEEE standard?",
        "IEEE 802.3", [("IEEE 802.11", "802.11 is wireless LAN (Wi-Fi)."),
                       ("IEEE 802.5", "802.5 is Token Ring."),
                       ("IEEE 802.15", "802.15 covers wireless personal area networks.")],
        "IEEE 802.3 is the Ethernet standard for wired LANs. The 802.11 family covers wireless LANs.",
        basis="IEEE 802.3", lv="L2", trap="Swapping 802.3 (wired) and 802.11 (wireless).")

    # ================= Networking devices =================
    k.mt("ck-networking-devices")
    k.f("Which device forwards data packets between different networks using IP addresses?",
        "Router", ["Hub", "Repeater", "Modem"],
        "A router joins different networks and chooses paths for packets based on their IP addresses. Home routers link a local network to the internet.",
        trap="A hub just repeats signals and cannot route between networks.")
    k.f("The word 'modem' is short for:",
        "Modulator-demodulator", ["Mode emulator", "Modular demultiplexer", "Monitor-detector"],
        "A modem modulates digital data into signals suited to the transmission line and demodulates incoming signals back into digital data. It connects a computer or router to a service provider's line.",
        trap="It has nothing to do with emulating modes.")
    k.f("Which device sends incoming data out to every port, regardless of the destination?",
        "Hub", ["Switch", "Router", "Bridge"],
        "A hub broadcasts every incoming signal to all its ports. It has no way to identify the intended recipient.",
        trap="A switch forwards only to the destination port.")
    k.f("Which device uses MAC addresses to forward a frame only to the port where the destination device is connected?",
        "Switch", ["Hub", "Repeater", "Modem"],
        "A switch learns which MAC address is on each port and forwards frames only where they are needed. This reduces unnecessary traffic compared with a hub.",
        trap="A hub cannot read MAC addresses and floods all ports.")
    k.f("Which device regenerates a weakened signal so that it can travel a longer distance?",
        "Repeater", ["Router", "Gateway", "Firewall"],
        "A repeater receives a weak signal, regenerates it and retransmits it. This extends the distance a network segment can cover.",
        trap="A router chooses paths; it is not used merely to extend cable distance.")
    k.f("What is the full form of NIC?",
        "Network Interface Card", ["Network Internal Circuit", "Node Interface Connector", "Network Integrated Chip"],
        "NIC stands for Network Interface Card. It is the hardware that lets a computer connect to a network, and it carries the device's MAC address.",
        trap="'Interface Card', not 'Internal Circuit'.")
    k.o("Which device connects two networks that use different protocols by translating between them?",
        "Gateway", [("Repeater", "A repeater only regenerates signals."),
                    ("Hub", "A hub only repeats signals to all ports."),
                    ("Switch", "A switch forwards frames within one network type.")],
        "A gateway performs protocol conversion so that dissimilar networks can communicate. It acts as an entry and exit point between them.",
        lv="L2", trap="Picking a switch because it also connects devices.")
    k.o("Which device connects two LAN segments and filters traffic between them using MAC addresses, typically with only a few ports?",
        "Bridge", [("Router", "A router uses IP addresses, not MAC filtering, to join networks."),
                   ("Hub", "A hub does not filter traffic."),
                   ("Modem", "A modem converts signals for a service line.")],
        "A bridge links two LAN segments and passes a frame across only if its destination MAC address is on the other side. A switch is essentially a multi-port bridge.",
        doubt=(1, "bridge/switch distinction is a textbook simplification"),
        trap="Choosing router, which works with IP addresses.")
    k.o("Consider the following statements:\n1. A hub forwards incoming data to all of its ports.\n2. A switch learns the MAC addresses of devices connected to its ports.\n3. A router maintains a routing table to choose paths for packets.\nWhich of the statements given above is/are correct?",
        "1, 2 and 3", [("1 and 2 only", "Statement 3 is also correct."),
                       ("2 and 3 only", "Statement 1 is also correct."),
                       ("1 and 3 only", "Statement 2 is also correct.")],
        "A hub floods all ports, a switch builds a MAC address table, and a router uses a routing table to select paths. All three statements describe the devices correctly.",
        trap="Doubting statement 1 because hubs seem too simple.")
    k.o("Which network security device or software monitors incoming and outgoing traffic and blocks it according to predefined rules?",
        "Firewall", [("Repeater", "A repeater has no filtering function."),
                     ("Modem", "A modem converts signals only."),
                     ("Hub", "A hub forwards everything to all ports.")],
        "A firewall inspects network traffic and allows or blocks it based on a set of security rules. It can be hardware, software or both.",
        lv="L2", trap="Thinking a router alone always provides rule-based security.")
    k.o("In a branch office, laptops and phones need to join the existing wired LAN without cables. Which device is added for this purpose?",
        "Wireless access point", [("Repeater", "A repeater extends a cable segment."),
                                  ("Network hub", "A hub has only wired ports."),
                                  ("Modem", "A modem links to the service provider's line.")],
        "A wireless access point lets Wi-Fi devices connect to a wired network. It bridges wireless clients onto the LAN.",
        lv="L2", trap="Choosing a modem, which connects to the outside line, not to wireless clients.")
    k.o("A branch LAN built on a hub suffers from frequent collisions and slow performance. Replacing the hub with which device would most directly reduce collisions?",
        "Switch", [("Repeater", "A repeater extends the same collision domain."),
                   ("Modem", "A modem does not segment a LAN."),
                   ("Bigger hub", "All hub ports share one collision domain.")],
        "Each switch port forms its own collision domain and frames go only to the destination port. A hub puts all devices into a single collision domain.",
        lv="L3", trap="Thinking a larger hub adds capacity.")

    # ================= OSI model and IP addressing =================
    k.mt("ck-osi-model-and-ip-addressing")
    k.f("How many layers does the OSI reference model have?",
        "7", ["4", "5", "6"],
        "The OSI reference model has seven layers, from Physical at the bottom to Application at the top. The TCP/IP model is usually described with four layers.",
        basis="OSI reference model, ISO/IEC 7498-1", trap="Four is the TCP/IP model.")
    k.f("Which is the topmost layer of the OSI model, closest to the user?",
        "Application layer", ["Physical layer", "Session layer", "Transport layer"],
        "The Application layer (layer 7) is the top of the OSI model. It provides network services directly to user applications.",
        basis="OSI reference model, ISO/IEC 7498-1", trap="The Physical layer is the bottom layer.")
    k.f("An IPv4 address is how many bits long?",
        "32", ["16", "64", "128"],
        "An IPv4 address is 32 bits long, usually written as four decimal numbers separated by dots. IPv6 addresses are 128 bits.",
        basis="RFC 791 (IPv4)", trap="128 bits is IPv6.")
    k.f("Which OSI layer is responsible for logical addressing and routing packets between networks?",
        "Network layer", ["Data link layer", "Transport layer", "Session layer"],
        "The Network layer (layer 3) handles logical (IP) addressing and routing. Routers operate at this layer.",
        basis="OSI reference model, ISO/IEC 7498-1", trap="The Data link layer uses MAC addresses within one network.")
    k.f("Which OSI layer deals with the transmission of raw bits over cables or radio?",
        "Physical layer", ["Data link layer", "Network layer", "Presentation layer"],
        "The Physical layer (layer 1) transmits raw bits over the medium. It covers cables, connectors, voltages and signals.",
        basis="OSI reference model, ISO/IEC 7498-1", trap="The Data link layer frames bits; it does not carry raw signals.")
    k.f("Which of the following is a valid IPv4 address?",
        "192.168.10.25", ["192.168.300.1", "192.168.10", "192.168.1.1.5"],
        "An IPv4 address has four octets, each from 0 to 255. Values above 255 or a wrong number of octets make an address invalid.",
        lv="L2", trap="Accepting 300 as an octet value.")
    k.o("Which of the following IPv4 addresses belongs to a private address range?",
        "10.25.4.1", [("8.8.8.8", "This is a public address."),
                      ("172.32.0.1", "The private 172 range runs only from 172.16 to 172.31."),
                      ("11.0.0.1", "Only the 10.0.0.0/8 block is private, not 11.x.")],
        "The private IPv4 ranges are 10.0.0.0/8, 172.16.0.0/12 (172.16-172.31) and 192.168.0.0/16. Such addresses are used inside organisations and are not routed on the public internet.",
        basis="RFC 1918", lv="L3", trap="Assuming all 172.x addresses are private.")
    k.o("In classful IPv4 addressing, an address whose first octet lies between 128 and 191 belongs to which class?",
        "Class B", [("Class A", "Class A covers first octets 1 to 126."),
                    ("Class C", "Class C covers 192 to 223."),
                    ("Class D", "Class D (224 to 239) is for multicast.")],
        "Class B addresses have a first octet from 128 to 191 and a default mask of 255.255.0.0. Classful addressing has largely been replaced by CIDR but remains a standard exam concept.",
        lv="L2", doubt=(1, "Class A boundary quoted as 1-126 because 127 is reserved for loopback; some texts say 0-127"),
        trap="Mixing up the Class B and Class C ranges.")
    k.o("A network uses the subnet mask 255.255.255.0 (/24). How many usable host addresses does one such subnet provide?",
        "254", [("256", "Two addresses are reserved for network and broadcast."),
                ("255", "Both the network and broadcast addresses must be excluded."),
                ("252", "Only two addresses are reserved, not four.")],
        "A /24 mask leaves 8 host bits, giving 2^8 = 256 addresses. Subtracting the network and broadcast addresses leaves 254 usable hosts.",
        lv="L3", trap="Forgetting to subtract the network and broadcast addresses.")
    k.o("Consider the following statements about the OSI layers at which devices mainly operate:\n1. A router operates at the Network layer.\n2. A switch operates at the Data link layer.\n3. A hub operates at the Transport layer.\nWhich of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "Statement 2 is also correct."),
                         ("2 and 3 only", "Statement 3 is false; a hub is a Physical layer device."),
                         ("1, 2 and 3", "Statement 3 is false.")],
        "Routers work at layer 3 using IP addresses and switches at layer 2 using MAC addresses. A hub only repeats signals, so it is a layer 1 (Physical) device.",
        basis="OSI reference model, ISO/IEC 7498-1",
        doubt=(1, "multilayer (layer 3) switches exist; the classic layer 2 mapping is assumed"),
        trap="Placing the hub above the Physical layer.")
    k.o("The IPv4 address 127.0.0.1 is reserved for which purpose?",
        "Loopback to the local host", [("Broadcast to all hosts", "Limited broadcast is 255.255.255.255."),
                                       ("The default gateway", "Gateways have no fixed reserved address."),
                                       ("Multicast group traffic", "Multicast uses 224.0.0.0 to 239.255.255.255.")],
        "127.0.0.1 is the loopback address, used by a computer to send traffic to itself, often for testing. The whole 127.0.0.0/8 block is reserved for loopback.",
        lv="L2", trap="Confusing loopback with the broadcast address.")
    k.o("Data encryption, compression and translation between data formats are functions of which OSI layer?",
        "Presentation layer", [("Session layer", "The Session layer manages dialogues between applications."),
                               ("Transport layer", "The Transport layer handles end-to-end delivery."),
                               ("Application layer", "The Application layer offers services to user programs.")],
        "The Presentation layer (layer 6) handles data representation, including encryption, compression and format translation. It sits between the Session and Application layers.",
        basis="OSI reference model, ISO/IEC 7498-1", lv="L2", trap="Assigning encryption to the Application layer.")

    # ================= Web browsers and browsing privacy =================
    k.mt("ck-web-browsers-and-browsing-privacy")
    k.f("A small text file that a website stores on a user's device to remember information such as login status or preferences is called a:",
        "Cookie", ["Plug-in", "Bookmark", "Firewall"],
        "A cookie is a small piece of data a website saves through the browser on the user's device. It helps the site recognise the user on later visits.",
        trap="A bookmark is saved by the user, not by the website.")
    k.f("The browser feature that stores copies of web page files such as images so that pages load faster on a later visit is the:",
        "Cache", ["History", "Cookie", "Address bar"],
        "The browser cache keeps local copies of web resources. Reusing them avoids downloading the same files again.",
        trap="History lists visited pages; it does not store their files.")
    k.f("The list of web pages a user has visited, kept by the browser, is called the browsing:",
        "History", ["Cache", "Bookmark", "Toolbar"],
        "Browsing history is the browser's record of visited pages. Users can view or clear it from the browser's settings.",
        trap="Cache stores page files, while history stores the list of visits.")
    k.f("Saving a web page's address in the browser for quick access later is called:",
        "Bookmarking", ["Caching", "Browsing", "Uploading"],
        "A bookmark (or favourite) saves a page's address so the user can return to it with one click. It is created deliberately by the user.",
        trap="Caching is automatic and stores page files, not a saved link.")
    k.f("What is the full form of URL?",
        "Uniform Resource Locator", ["Universal Resource Link", "Uniform Reference Locator", "Unified Resource Link"],
        "URL stands for Uniform Resource Locator. It is the address used to locate a resource on the web.",
        trap="'Locator', not 'Link'.")
    k.f("A padlock icon in the browser's address bar indicates that:",
        "The connection uses HTTPS", ["The site is government-run", "The page has no adverts", "The site blocks all cookies"],
        "The padlock shows that the connection to the site is encrypted using HTTPS. It concerns the security of the connection, not the content of the site.",
        trap="Reading the padlock as an endorsement of the site's owner.")
    k.o("Consider the following statements about private or incognito browsing:\n1. The browser does not keep the history of the private session after the private window is closed.\n2. Private mode hides the user's browsing activity from the internet service provider and employer network.\n3. Files downloaded during a private session remain on the device after the window is closed.\nWhich of the statements given above is/are correct?",
        "1 and 3 only", [("1 only", "Statement 3 is also correct."),
                         ("1 and 2 only", "Statement 2 is false; the network can still see the traffic."),
                         ("1, 2 and 3", "Statement 2 is false.")],
        "Private mode stops the browser from saving local history, cookies and form data after the session ends, but downloaded files stay on the device. It does not hide activity from the network operator, the ISP or the websites visited.",
        lv="L3", doubt=(1, "browser implementations differ in detail; core behaviour assumed"),
        trap="Believing private mode makes the user anonymous on the network.")
    k.o("A customer sees the padlock icon on a website that imitates a bank's login page. What does the padlock actually guarantee?",
        "The connection is encrypted", [("The site belongs to the bank", "Fraud sites can also obtain certificates."),
                                        ("The site is free of malware", "Encryption says nothing about malware."),
                                        ("The site is RBI-approved", "No such approval is implied.")],
        "The padlock confirms only that traffic between the browser and the site is encrypted with HTTPS. A phishing site can also use HTTPS, so the user must still check the exact domain name.",
        lv="L3", trap="Treating the padlock as proof that the site is genuine.")
    k.o("Cookies set by a domain other than the one shown in the address bar, often used to track users across many websites, are called:",
        "Third-party cookies", [("First-party cookies", "These are set by the site actually being visited."),
                                ("Session cookies", "This term is about lifetime, not origin."),
                                ("Secure cookies", "This is a flag for HTTPS-only sending.")],
        "Third-party cookies come from domains other than the visited site, such as advertising networks embedded in the page. They are widely used for cross-site tracking.",
        lv="L2", trap="Confusing origin (first/third party) with lifetime (session/persistent).")
    k.o("A user keeps seeing an outdated version of a web page even after the site has been updated. Clearing which browser data is most likely to fix this?",
        "Cache", [("Bookmarks", "Bookmarks store links, not page content."),
                  ("Download list", "This only lists downloaded files."),
                  ("Saved passwords", "Passwords do not affect page content.")],
        "The browser may be loading stored copies of the page from its cache. Clearing the cache forces it to fetch fresh files from the server.",
        lv="L2", trap="Clearing history, which removes the list of visits but not cached files.")
    k.o("How does a session cookie differ from a persistent cookie?",
        "It ends when the browser closes", [("It never expires", "That describes no standard cookie type."),
                                                   ("It is kept on the web server", "Cookies are stored by the browser."),
                                                   ("It is always third-party", "Session cookies are usually first-party.")],
        "A session cookie lasts only for the browsing session and is removed when the browser is closed. A persistent cookie has an expiry date and survives restarts until then.",
        lv="L2", trap="Assuming every cookie stays until manually deleted.")
    k.o("In the URL 'https://www.examplebank.in/loans/home.html', which part is the path to the specific resource on the server?",
        "/loans/home.html", [("https", "This is the protocol (scheme)."),
                             ("www.examplebank.in", "This is the domain (host) name."),
                             (".in", "This is the top-level domain.")],
        "A URL is made of a scheme (https), a host or domain name (www.examplebank.in) and a path (/loans/home.html). The path identifies the resource on that server.",
        lv="L2", trap="Taking the domain name for the path.")
