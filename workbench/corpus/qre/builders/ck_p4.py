"""QRE-CK-A part: Office Productivity Software (MS Excel, MS PowerPoint, MS Word)."""


def add_all(k):
    # ================= MS Excel cell references, shortcuts and display behaviour =================
    k.mt("ck-ms-excel-cell-references")
    k.f("In MS Excel, which cell reference stays fixed in both column and row when the formula is copied?",
        "$A$1", ["A1", "A$1", "$A1"],
        "A dollar sign before the column letter and before the row number locks both parts. A1 is fully relative, while A$1 and $A1 are mixed references.",
        basis="Microsoft Office documented behaviour", trap="A$1 locks only the row, not the column.")
    k.f("While editing a formula in MS Excel, which key cycles a cell reference through absolute, mixed and relative forms?",
        "F4", ["F2", "F5", "F9"],
        "Pressing F4 with the cursor on a reference rotates it through $A$1, A$1, $A1 and A1. F2 edits the active cell, F5 opens Go To and F9 recalculates.",
        basis="Microsoft Office documented behaviour", trap="F2 puts the cell in edit mode; it does not change reference type.")
    k.f("Which MS Excel shortcut enters the system date into the active cell as a fixed value?",
        "Ctrl+;", ["Ctrl+Shift+;", "Alt+;", "Ctrl+D"],
        "Ctrl+; (semicolon) types the date as a static value that does not update. Ctrl+Shift+; enters the time, and Ctrl+D fills down.",
        basis="Microsoft Office documented behaviour", trap="Ctrl+Shift+; inserts the time, not the date.")
    k.f("An MS Excel cell holding a valid date shows #### across its width. What is the most likely cause?",
        "The column is too narrow", ["The date is invalid text", "The formula divides by zero", "The cell is locked"],
        "Excel shows a row of hash signs when a number or date is too wide for the column. Widening the column displays the value normally.",
        basis="Microsoft Office documented behaviour", trap="#### is a display issue, not a formula error such as #DIV/0!.")
    k.f("In an MS Excel worksheet, the intersection of a row and a column is called a",
        "cell", ["range", "field", "tab"],
        "Each cell is the meeting point of one column and one row and is named by them, such as B4. A range is a group of cells.",
        basis="concept", trap="A range is a block of several cells, not a single intersection.")
    k.o("Cell C1 holds =A1*$B$1. If C1 is copied to C3, which formula appears in C3?",
        "=A3*$B$1", [("=A1*$B$3", "the relative part changes, the absolute part does not"),
                     ("=A3*$B$3", "$B$1 is fully absolute and cannot shift"),
                     ("=A1*$B$1", "A1 is relative and moves down two rows")],
        "The relative reference A1 shifts down by two rows to A3 because the copy moves two rows down. The absolute reference $B$1 stays the same.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Assuming every reference shifts when copied.")
    k.o("Cell C2 holds =$A1+B$1. If C2 is copied to E5, which formula appears in E5?",
        "=$A4+D$1", [("=$A1+D$4", "the row of $A1 is relative and the row of B$1 is fixed"),
                     ("=$C4+D$1", "the column of $A1 is locked by the dollar sign"),
                     ("=$A4+B$1", "the column of B$1 is relative and moves two columns")],
        "The copy moves two columns right and three rows down. In $A1 only the row moves (to 4); in B$1 only the column moves (to D).",
        basis="Microsoft Office documented behaviour", lv="L4", trap="Moving the locked part of a mixed reference.")
    k.o("With the cursor on the reference A1 in an MS Excel formula, F4 is pressed three times. What does the reference become?",
        "$A1", [("A$1", "this is the result after two presses"),
                ("$A$1", "this is the result after one press"),
                ("A1", "this returns only after four presses")],
        "F4 cycles A1 to $A$1, then A$1, then $A1, and a fourth press returns to A1. Three presses therefore give the column-locked form $A1.",
        basis="Microsoft Office documented behaviour", lv="L3",
        doubt=(1, "F4 cycle order taken from Office documentation; verify against an Excel build"))
    k.o("Consider the following statements about MS Excel:\n1. A$1 keeps the row fixed when the formula is copied down.\n2. Ctrl+Shift+; enters the system time into a cell.\n3. A cell showing #### always contains a formula error.\nWhich of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "statement 2 is also correct"),
                         ("2 and 3 only", "statement 3 is wrong; #### is usually a width issue"),
                         ("1, 2 and 3", "statement 3 is wrong")],
        "The dollar before the row number locks the row, and Ctrl+Shift+; enters the time. A #### display normally means the column is too narrow for the value, not an error.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Treating #### as an error value.")
    k.o("In MS Excel 2010 and later (.xlsx format), what is the label of the last column of a worksheet?",
        "XFD", [("IV", "this was the last column in Excel 2003 and earlier"),
                ("ZZ", "Excel columns go well beyond two-letter labels"),
                ("XEZ", "this is not the final column label")],
        "Since Excel 2007, a worksheet has 16,384 columns ending at XFD and 1,048,576 rows. The older .xls grid ended at column IV.",
        basis="Microsoft Office documented behaviour", lv="L3",
        doubt=(1, "grid size has been stable since Excel 2007 but is a version fact"))
    k.o("Which formula correctly refers to cell A1 on a worksheet named Sheet2 from another sheet?",
        "=Sheet2!A1", [("=Sheet2:A1", "a colon denotes a range, not a sheet"),
                       ("=Sheet2.A1", "the full stop is not Excel's sheet separator"),
                       ("=Sheet2#A1", "the hash sign is not a sheet separator")],
        "Excel separates a sheet name from a cell address with an exclamation mark. A colon is used for ranges such as A1:A10.",
        basis="Microsoft Office documented behaviour", lv="L2", trap="Using the range colon as a sheet separator.")
    k.o("Which MS Excel shortcut selects the entire column of the active cell?",
        "Ctrl+Space", [("Shift+Space", "this selects the entire row"),
                       ("Ctrl+A", "this selects the data region or the whole sheet"),
                       ("Alt+Space", "this opens the window control menu")],
        "Ctrl+Spacebar selects the whole column, and Shift+Spacebar selects the whole row. Ctrl+A selects the data region or the entire sheet.",
        basis="Microsoft Office documented behaviour", lv="L2", trap="Swapping the row and column selection shortcuts.")

    # ================= MS Excel charts and macros =================
    k.mt("ck-ms-excel-charts-and-macros")
    k.f("Macros in MS Excel are recorded and written in which language?",
        "VBA", ["SQL", "Java", "Python"],
        "Excel macros are stored as Visual Basic for Applications (VBA) code. The macro recorder converts user actions into VBA.",
        basis="Microsoft Office documented behaviour", trap="SQL queries data; it is not Excel's macro language.")
    k.f("Which file extension is used for a macro-enabled MS Excel workbook?",
        ".xlsm", [".xlsx", ".xltx", ".csv"],
        "The .xlsm format stores a workbook along with its VBA macros. The standard .xlsx format cannot hold macros.",
        basis="Microsoft Office documented behaviour", trap=".xlsx is the default workbook format and is macro-free.")
    k.f("Which MS Excel chart type is best suited to show each part's share of a whole?",
        "Pie chart", ["Line chart", "Scatter chart", "Stock chart"],
        "A pie chart divides a circle into slices sized by each value's share of the total. Line charts suit trends over time.",
        basis="concept", trap="Line charts show trends, not shares of a total.")
    k.f("Pressing F11 with data selected in MS Excel does what?",
        "Makes a chart on a new sheet", ["Opens the Visual Basic Editor", "Checks spelling of the sheet", "Saves the workbook as a copy"],
        "F11 creates a default chart of the selected data on a separate chart sheet. Alt+F11 opens the Visual Basic Editor.",
        basis="Microsoft Office documented behaviour", trap="Alt+F11, not F11, opens the VBA editor.")
    k.f("Which MS Excel ribbon tab, hidden by default, holds the Visual Basic and Macro Security commands?",
        "Developer", ["Review", "Data", "Formulas"],
        "The Developer tab carries Visual Basic, Macros, Record Macro and Macro Security. It must be switched on in Excel Options before it appears.",
        basis="Microsoft Office documented behaviour", trap="The Formulas tab holds functions, not VBA tools.")
    k.o("Which MS Excel shortcut opens the Visual Basic Editor?",
        "Alt+F11", [("Alt+F8", "this opens the Macro dialog box"),
                    ("Shift+F11", "this inserts a new worksheet"),
                    ("Ctrl+F8", "this is not the VBA editor shortcut")],
        "Alt+F11 opens the Visual Basic Editor where macro code can be viewed and edited. Alt+F8 lists macros so they can be run.",
        basis="Microsoft Office documented behaviour", lv="L2", trap="Mixing up Alt+F8 (macro list) and Alt+F11 (editor).")
    k.o("Consider the following statements about MS Excel:\n1. F11 creates a chart of the selected data on a separate chart sheet.\n2. Alt+F1 creates an embedded chart on the active worksheet.\n3. Alt+F8 opens the Visual Basic Editor.\nWhich of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "statement 2 is also correct"),
                         ("2 and 3 only", "statement 3 is wrong"),
                         ("1, 2 and 3", "Alt+F8 opens the Macro dialog box")],
        "F11 places a chart on its own chart sheet, while Alt+F1 embeds it on the active sheet. Alt+F8 opens the Macro dialog; Alt+F11 opens the editor.",
        basis="Microsoft Office documented behaviour", lv="L3",
        doubt=(1, "Alt+F1 embedded-chart shortcut is long-standing but worth checking in a live build"))
    k.o("A workbook containing a recorded macro is saved in the .xlsx format. What happens to the macro?",
        "It is discarded", [("It is kept but disabled", ".xlsx cannot store VBA at all"),
                            ("It moves to .xlsm format", "Excel does not convert the format by itself"),
                            ("It runs when the file opens", "macros are not kept in .xlsx")],
        "Excel warns that the VB project cannot be saved in a macro-free workbook, and saving as .xlsx drops the code. To keep macros the file must be saved as .xlsm.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Assuming macros survive in .xlsx in a disabled state.")
    k.o("A user wants a recorded macro to act on cells relative to whichever cell is active when it runs. What should be switched on before recording?",
        "Use Relative References", [("Macro Security", "this controls which macros may run"),
                                    ("Personal Macro Workbook", "this decides where the macro is stored"),
                                    ("Absolute Mode", "no such recorder setting exists")],
        "By default the recorder stores fixed cell addresses. Turning on Use Relative References records moves relative to the active cell.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Confusing the storage location with the reference mode.")
    k.o("Storing a recorded macro in the Personal Macro Workbook means the macro is",
        "usable in every workbook on that PC", [("usable only in the workbook recorded", "that is the This Workbook option"),
                                               ("shared with all network users", "the file is stored per user, locally"),
                                               ("run automatically on every file", "storage does not make it auto-run")],
        "The Personal Macro Workbook (PERSONAL.XLSB) opens hidden whenever Excel starts, so its macros are available in any workbook. It is kept in the user's local startup folder.",
        basis="Microsoft Office documented behaviour", lv="L3",
        doubt=(2, "file name and per-user scope of PERSONAL.XLSB as documented; storage path may vary"))
    k.o("Which MS Excel chart type plots numerical values on both the horizontal and the vertical axis, making it suitable for showing the relationship between two variables?",
        "Scatter (XY)", [("Column", "its horizontal axis holds categories"),
                         ("Line", "its horizontal axis is a category axis"),
                         ("Area", "it shows magnitude over categories")],
        "A scatter chart treats both axes as value axes, so each point is a pair of numbers. Line and column charts use a category axis for the horizontal axis.",
        basis="concept", lv="L3", trap="Line charts look similar but space categories evenly.")
    k.o("Tiny charts that sit inside a single worksheet cell to show a trend in a row of data are called",
        "Sparklines", [("Data Bars", "these are conditional formatting bars, not charts"),
                       ("Thumbnails", "this is not an Excel chart feature"),
                       ("Micro Charts", "this is not the Excel feature name")],
        "Sparklines, added in Excel 2010, draw a small line, column or win/loss chart inside one cell. Data Bars are a conditional formatting option, not a chart.",
        basis="Microsoft Office documented behaviour", lv="L2", trap="Data Bars also sit in cells but are conditional formatting.")

    # ================= MS Excel formulas and functions =================
    k.mt("ck-ms-excel-formulas-and-functions")
    k.f("Every formula typed into an MS Excel cell must begin with which symbol?",
        "=", ["@", "#", "$"],
        "Excel treats an entry as a formula only when it starts with the equal sign. The dollar sign marks absolute references inside a formula.",
        basis="Microsoft Office documented behaviour", trap="$ is used for absolute references, not to start a formula.")
    k.f("Which MS Excel function counts only the cells in a range that contain numbers?",
        "COUNT", ["COUNTA", "COUNTBLANK", "COUNTIF"],
        "COUNT counts numeric entries only. COUNTA counts every non-empty cell, and COUNTBLANK counts empty cells.",
        basis="Microsoft Office documented behaviour", trap="COUNTA also counts text entries.")
    k.f("Which shortcut inserts the AutoSum (SUM) formula in MS Excel?",
        "Alt+=", ["Ctrl+=", "Shift+=", "Alt+S"],
        "Alt plus the equal sign inserts a SUM formula for the adjacent range. It works the same as the AutoSum button on the Home tab.",
        basis="Microsoft Office documented behaviour", trap="The modifier is Alt, not Ctrl.")
    k.f("What does =ROUND(3.456,2) return in MS Excel?",
        "3.46", ["3.45", "3.5", "3.4"],
        "ROUND keeps the stated number of decimal places, so two places gives 3.46 because the third digit is 6. Truncating would wrongly give 3.45.",
        basis="Microsoft Office documented behaviour", trap="Cutting off digits instead of rounding gives 3.45.")
    k.f("Cell A1 holds 10 and cell B1 is empty. What does =A1/B1 show in MS Excel?",
        "#DIV/0!", ["#N/A", "#VALUE!", "#REF!"],
        "An empty cell is treated as zero in arithmetic, so the formula divides by zero. Excel shows the divide-by-zero error in that case.",
        basis="Microsoft Office documented behaviour", trap="#N/A signals a missing lookup value, not division by zero.")
    k.o("Cells A1:A5 hold 5, the text Pune, an empty cell, 0 and 12 in that order. What do =COUNT(A1:A5) and =COUNTA(A1:A5) return?",
        "3 and 4", [("3 and 5", "COUNTA ignores the empty cell"),
                    ("2 and 4", "COUNT includes the zero, which is a number"),
                    ("4 and 5", "COUNT ignores the text entry")],
        "COUNT counts the numbers 5, 0 and 12, giving 3. COUNTA counts every non-empty cell, so 5, Pune, 0 and 12 give 4.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Forgetting that zero is a number for COUNT.")
    k.o("Consider the following statements about =VLOOKUP(E2,A2:C50,3,FALSE) in MS Excel:\n1. If E2 has no exact match in column A, the formula returns #N/A.\n2. The value 3 means the result is taken from the third column of A2:C50.\n3. E2 is searched for in the last column of the table.\nWhich of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "statement 2 is also correct"),
                         ("2 and 3 only", "VLOOKUP searches the first column"),
                         ("1, 2 and 3", "statement 3 is wrong")],
        "FALSE forces an exact match, and a missing value returns #N/A. VLOOKUP always searches the first column of the table and returns from the column number given.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Thinking VLOOKUP can search any column of the table.")
    k.o("A2:A6 hold North, South, North, East, North and B2:B6 hold 100, 250, 300, 150, 50. What does =SUMIF(A2:A6,\"North\",B2:B6) return?",
        "450", [("400", "this omits the last North row"),
                ("350", "this omits the first North row"),
                ("850", "this is the total of all rows")],
        "SUMIF adds the B values on rows where column A equals North: 100 + 300 + 50 = 450. Rows for South and East are ignored.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Adding every value instead of only matching rows.")
    k.o("A1 holds 55 and B1 holds 38. What does =IF(AND(A1>=40,B1>=40),\"Pass\",\"Fail\") return?",
        "Fail", [("Pass", "AND needs both conditions to be true"),
                 ("FALSE", "IF returns the text given for the false case"),
                 ("#VALUE!", "the formula is valid and raises no error")],
        "AND is TRUE only when every condition holds, and 38 is below 40, so AND gives FALSE. IF then returns its third argument, Fail.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Reading AND as if it were OR.")
    k.o("A user types =SUMM(A1:A3) by mistake. Which error does MS Excel display?",
        "#NAME?", [("#VALUE!", "this arises from wrong data types, such as text in arithmetic"),
                   ("#REF!", "this arises from an invalid cell reference"),
                   ("#N/A", "this arises when a lookup value is not found")],
        "Excel cannot recognise SUMM as a function name, so it shows the name error. Correcting the spelling to SUM clears it.",
        basis="Microsoft Office documented behaviour", lv="L2", trap="#VALUE! is about data types, not unknown names.")
    k.o("Consider the following statements about MS Excel error values:\n1. #N/A means a formula divides by zero.\n2. #REF! appears when a formula refers to a cell that has been deleted.\n3. =\"abc\"+5 returns #VALUE!.\nWhich of the statements given above is/are correct?",
        "2 and 3 only", [("1 and 2 only", "statement 1 is wrong"),
                         ("2 only", "statement 3 is also correct"),
                         ("1, 2 and 3", "#N/A means a value is not available")],
        "Deleting a referenced cell produces #REF!, and adding text to a number produces #VALUE!. Division by zero gives #DIV/0!, while #N/A means a value is not available.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Confusing #N/A with #DIV/0!.")
    k.o("What does =ROUND(1234.567,-2) return in MS Excel?",
        "1200", [("1234.57", "this rounds to two decimal places, not hundreds"),
                 ("1230", "this rounds to the nearest ten"),
                 ("1300", "34 is below 50, so it rounds down")],
        "A negative second argument rounds to the left of the decimal point, so -2 rounds to the nearest hundred. 1234.567 is nearer 1200 than 1300.",
        basis="Microsoft Office documented behaviour", lv="L4",
        doubt=(1, "negative num_digits behaviour of ROUND as documented; key verified by computation"))

    # ================= MS PowerPoint views and slide show controls =================
    k.mt("ck-ms-powerpoint-views")
    k.f("Which key starts a PowerPoint slide show from the first slide?",
        "F5", ["Shift+F5", "F7", "F12"],
        "F5 runs the slide show from the beginning. Shift+F5 starts from the selected slide, and F7 runs the spelling check.",
        basis="Microsoft Office documented behaviour", trap="Shift+F5 starts from the selected slide, not slide 1.")
    k.f("Which shortcut starts a PowerPoint slide show from the slide selected in Normal view?",
        "Shift+F5", ["F5", "F7", "Ctrl+P"],
        "Shift+F5 begins the show at the selected slide. Plain F5 always starts from the first slide.",
        basis="Microsoft Office documented behaviour", trap="Plain F5 always starts from slide 1.")
    k.f("Which key ends a running PowerPoint slide show?",
        "Esc", ["Enter", "Tab", "Home"],
        "Esc stops the slide show and returns to the previous view. Enter advances to the next slide, and Home jumps to the first slide.",
        basis="Microsoft Office documented behaviour", trap="Enter moves forward; it does not end the show.")
    k.f("Which PowerPoint view shows all slides as thumbnails so they can be rearranged easily?",
        "Slide Sorter", ["Notes Page", "Reading View", "Normal"],
        "Slide Sorter displays every slide as a thumbnail for reordering, copying or deleting. Normal view is the main editing view.",
        basis="Microsoft Office documented behaviour", trap="Normal view shows a thumbnail pane but is meant for editing one slide.")
    k.f("Which PowerPoint view is the default view used for creating and editing slides?",
        "Normal", ["Slide Sorter", "Notes Page", "Reading View"],
        "Normal view opens by default and shows the slide being edited with thumbnails and a notes pane. The other views serve sorting, notes or previewing.",
        basis="Microsoft Office documented behaviour", trap="Slide Sorter is for arranging slides, not editing them.")
    k.o("Consider the following statements about a running PowerPoint slide show:\n1. Pressing B turns the screen black.\n2. Pressing W turns the screen white.\n3. Pressing Esc returns to the previous slide.\nWhich of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "statement 2 is also correct"),
                         ("2 and 3 only", "Esc ends the show"),
                         ("1, 2 and 3", "statement 3 is wrong")],
        "B blanks the screen to black and W to white; pressing the key again resumes the show. Esc ends the show, while P or Backspace goes back a slide.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Thinking Esc steps back one slide.")
    k.o("During a running slide show, a presenter wants to jump straight to slide 7. What should be done?",
        "Type 7 and press Enter", [("Press Ctrl+7", "this is not a slide navigation shortcut"),
                                   ("Press F7", "F7 is the spelling check in editing views"),
                                   ("Press Alt+7", "this is not a slide navigation shortcut")],
        "Typing a slide number and pressing Enter jumps to that slide during the show. This avoids clicking through the slides in between.",
        basis="Microsoft Office documented behaviour", lv="L2", trap="F7 is spelling, not a jump to slide 7.")
    k.o("Which PowerPoint mode lets the speaker see notes, a timer and the next slide on one screen while the audience sees only the slide?",
        "Presenter View", [("Reading View", "it plays the show inside the PowerPoint window"),
                           ("Notes Page view", "it is an editing view, not a live presenting mode"),
                           ("Slide Master view", "it edits the layouts of all slides")],
        "Presenter View uses two displays: the presenter screen shows notes, timer and upcoming slide, and the projector shows the slide. Notes Page view is used for editing and printing notes.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Notes Page view shows notes but is not used while presenting.")
    k.o("To change the title font on every slide of a presentation in one step, which should be edited?",
        "Slide Master", [("Slide Sorter", "it only reorders slides"),
                         ("Handout Master", "it controls printed handouts only"),
                         ("Normal view", "edits there affect one slide at a time")],
        "The Slide Master stores the fonts, placeholders and backgrounds that all slides inherit. Changing it updates every slide based on it.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Handout Master affects printouts, not slides.")
    k.o("Consider the following statements about PowerPoint views:\n1. Slide Sorter view is used to edit the text inside slide placeholders.\n2. Reading View plays the presentation inside the PowerPoint window rather than full screen.\n3. Notes Page view shows a slide with its speaker notes below it.\nWhich of the statements given above is/are correct?",
        "2 and 3 only", [("1 and 2 only", "statement 1 is wrong"),
                         ("3 only", "statement 2 is also correct"),
                         ("1, 2 and 3", "Slide Sorter does not allow text editing")],
        "Reading View runs the show in a window with the status bar visible, and Notes Page view shows the slide above its notes. Slide Sorter only arranges slides; text is edited in Normal view.",
        basis="Microsoft Office documented behaviour", lv="L3",
        doubt=(1, "Reading View was named Slide Show in Window in older versions; behaviour checked for 2010 onwards"))
    k.o("Which PowerPoint feature records how long the presenter spends on each slide so the show can later advance on its own?",
        "Rehearse Timings", [("Custom Slide Show", "this picks a subset of slides to show"),
                             ("Set Up Slide Show", "this sets show options but records nothing"),
                             ("Hide Slide", "this skips a slide during the show")],
        "Rehearse Timings runs the show with a timer and saves the time spent on each slide. Those timings can then drive automatic slide advance.",
        basis="Microsoft Office documented behaviour", lv="L2",
        doubt=(1, "Record Slide Show also saves timings in newer versions; key is the long-standing feature"))
    k.o("A slide marked with Hide Slide in PowerPoint is",
        "skipped in the show, kept in file", [("deleted when the file is saved", "hiding does not delete the slide"),
                                                    ("shown only in Presenter View", "it is skipped for the audience too"),
                                                    ("removed from Slide Sorter view", "it still appears there, marked as hidden")],
        "A hidden slide stays in the presentation and appears greyed out in Slide Sorter. It is skipped when the slide show runs unless the presenter jumps to it.",
        basis="Microsoft Office documented behaviour", lv="L2", trap="Thinking hidden slides are deleted.")

    # ================= MS Word page setup and formatting =================
    k.mt("ck-ms-word-page-setup")
    k.f("Which MS Word shortcut centre-aligns the selected paragraph?",
        "Ctrl+E", ["Ctrl+J", "Ctrl+L", "Ctrl+R"],
        "Ctrl+E applies centre alignment. Ctrl+L, Ctrl+R and Ctrl+J apply left, right and justified alignment.",
        basis="Microsoft Office documented behaviour", trap="Ctrl+C copies; centre alignment is Ctrl+E.")
    k.f("Which MS Word shortcut justifies the selected paragraph?",
        "Ctrl+J", ["Ctrl+E", "Ctrl+L", "Ctrl+R"],
        "Ctrl+J aligns text evenly to both left and right margins. Ctrl+E centres the paragraph instead.",
        basis="Microsoft Office documented behaviour", trap="Ctrl+E centres text; it does not justify it.")
    k.f("Which MS Word shortcut inserts a manual page break?",
        "Ctrl+Enter", ["Shift+Enter", "Alt+Enter", "Tab+Enter"],
        "Ctrl+Enter forces the following text to start on a new page. Shift+Enter inserts only a line break within the same paragraph.",
        basis="Microsoft Office documented behaviour", trap="Shift+Enter is a line break, not a page break.")
    k.f("In MS Word, the page orientation in which the page is wider than it is tall is called",
        "Landscape", ["Portrait", "Panorama", "Horizontal"],
        "Landscape orientation turns the page sideways so the width exceeds the height. Portrait is the usual upright orientation.",
        basis="Microsoft Office documented behaviour", trap="Portrait is the tall, upright orientation.")
    k.f("In MS Word, text that repeats at the top of every page, such as a document title, is placed in the",
        "header", ["footer", "footnote", "margin"],
        "A header appears in the top margin of each page, and a footer in the bottom margin. Footnotes hold notes linked to specific text.",
        basis="Microsoft Office documented behaviour", trap="The footer repeats at the bottom, not the top.")
    k.o("In an MS Word document with portrait pages, only page 5 must be landscape. What must be inserted around page 5?",
        "Section breaks", [("Page breaks", "page breaks cannot carry separate page setup"),
                           ("Column breaks", "these move text to the next column"),
                           ("Line breaks", "these only end a line")],
        "Orientation, margins and headers are stored per section, so page 5 must be its own section. Section breaks before and after it allow a different orientation.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="A page break starts a new page but keeps the same section settings.")
    k.o("Consider the following statements about MS Word:\n1. Ctrl+Enter inserts a page break.\n2. Shift+Enter starts a new paragraph.\n3. Ctrl+Shift+Enter inserts a column break.\nWhich of the statements given above is/are correct?",
        "1 and 3 only", [("1 and 2 only", "Shift+Enter inserts a line break"),
                         ("1 only", "statement 3 is also correct"),
                         ("1, 2 and 3", "statement 2 is wrong")],
        "Ctrl+Enter gives a page break and Ctrl+Shift+Enter a column break. Shift+Enter gives a line break that stays within the same paragraph.",
        basis="Microsoft Office documented behaviour", lv="L3",
        doubt=(1, "Ctrl+Shift+Enter column break is long-standing; behaviour in tables differs"))
    k.o("In MS Word's Page Setup, the gutter is",
        "extra margin kept for binding", [("the gap between text columns", "this is column spacing"),
                                         ("the distance of the header from the edge", "this is the header distance setting"),
                                         ("the area reserved for footnotes", "footnotes have no gutter setting")],
        "A gutter adds space to the side or top margin so that text is not hidden when pages are bound. Its position can be set to left or top.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Calling the space between columns a gutter, as in printing slang.")
    k.o("Pressing Ctrl+2 with a paragraph selected in MS Word does what?",
        "Sets double line spacing", [("Applies the Heading 2 style", "that is Ctrl+Alt+2"),
                                     ("Splits text into two columns", "columns are set from the Columns command"),
                                     ("Indents the text by 2 cm", "indent is not set by Ctrl+2")],
        "Ctrl+1, Ctrl+2 and Ctrl+5 set single, double and 1.5 line spacing. Heading 2 is applied with Ctrl+Alt+2.",
        basis="Microsoft Office documented behaviour", lv="L3",
        doubt=(1, "line spacing shortcuts are long-standing; Heading 2 distractor is Ctrl+Alt+2"))
    k.o("What is the effect of double-clicking the Format Painter button in MS Word instead of single-clicking it?",
        "It stays on for several pastes", [("It copies only the font colour", "it copies all formatting"),
                                           ("It clears all formatting", "that is Clear All Formatting"),
                                           ("It opens the Styles pane", "that is a separate command")],
        "A single click applies the copied formatting once, while a double click keeps Format Painter active for many selections. Pressing Esc switches it off.",
        basis="Microsoft Office documented behaviour", lv="L2", trap="Thinking a single click allows repeated use.")
    k.o("A paragraph whose first line starts at the left margin while every following line is indented further has a",
        "hanging indent", [("first-line indent", "this indents only the first line"),
                           ("right indent", "this moves the right edge of text"),
                           ("mirror indent", "this sets inside and outside indents")],
        "In a hanging indent the first line hangs to the left of the remaining lines. It is common in bibliographies and numbered lists.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="A first-line indent is the opposite arrangement.")
    k.o("Which MS Word Page Setup option makes the inside and outside margins of facing pages match for double-sided printing?",
        "Mirror margins", [("Different first page", "this is a header and footer option"),
                           ("Landscape orientation", "this changes page direction only"),
                           ("Vertical alignment", "this positions text between top and bottom")],
        "Mirror margins swap left and right margins on facing pages so they become inside and outside margins. This suits documents printed on both sides and bound.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Different first page affects headers, not margins.")

    # ================= MS Word ribbon, tabs and shortcuts =================
    k.mt("ck-ms-word-ribbon")
    k.f("What does Ctrl+I do to selected text in MS Word?",
        "Makes it italic", ["Inserts a hyperlink", "Indents it", "Inserts a table"],
        "Ctrl+I toggles italic formatting, just as Ctrl+B toggles bold and Ctrl+U underline. Ctrl+K inserts a hyperlink.",
        basis="Microsoft Office documented behaviour", trap="Ctrl+K, not Ctrl+I, inserts a hyperlink.")
    k.f("Which MS Word shortcut reverses the last action?",
        "Ctrl+Z", ["Ctrl+Y", "Ctrl+X", "Ctrl+R"],
        "Ctrl+Z undoes the last action, and Ctrl+Y redoes it. Ctrl+X cuts the selection.",
        basis="Microsoft Office documented behaviour", trap="Ctrl+Y is redo, not undo.")
    k.f("Which key starts the spelling and grammar check in MS Word?",
        "F7", ["F5", "F12", "F1"],
        "F7 opens the spelling and grammar check. F12 opens Save As and F1 opens Help.",
        basis="Microsoft Office documented behaviour", trap="F12 is Save As.")
    k.f("The Font and Paragraph groups are found on which MS Word ribbon tab?",
        "Home", ["Insert", "Review", "View"],
        "The Home tab holds the Clipboard, Font, Paragraph, Styles and Editing groups. It is the tab used most often for formatting.",
        basis="Microsoft Office documented behaviour", trap="The Insert tab adds objects; it does not hold the Font group.")
    k.f("Header, Footer and Page Number commands are found on which MS Word ribbon tab?",
        "Insert", ["Home", "Review", "View"],
        "The Insert tab has a Header & Footer group with Header, Footer and Page Number. It also inserts tables, pictures and links.",
        basis="Microsoft Office documented behaviour", trap="Headers are inserted objects, so they are on Insert, not Home.")
    k.o("Track Changes and New Comment are found on which MS Word ribbon tab?",
        "Review", [("References", "this holds citations and contents tables"),
                   ("Mailings", "this holds mail merge tools"),
                   ("View", "this holds document views and zoom")],
        "The Review tab groups proofing, comments and tracking tools. Track Changes records edits so others can accept or reject them.",
        basis="Microsoft Office documented behaviour", lv="L2", trap="References deals with citations, not reviewing edits.")
    k.o("Insert Footnote and Table of Contents are found on which MS Word ribbon tab?",
        "References", [("Insert", "it holds tables, pictures and headers"),
                       ("Review", "it holds comments and tracking"),
                       ("Mailings", "it holds mail merge")],
        "The References tab handles tables of contents, footnotes, citations, captions and indexes. Inserting a table grid is on the Insert tab.",
        basis="Microsoft Office documented behaviour", lv="L2", trap="A table of contents is not the same as a table on Insert.")
    k.o("Consider the following statements about MS Word:\n1. Mail Merge commands are on the Mailings tab.\n2. Ctrl+Y repeats the last action when there is nothing to redo.\n3. F12 opens Print Preview.\nWhich of the statements given above is/are correct?",
        "1 and 2 only", [("1 only", "statement 2 is also correct"),
                         ("2 and 3 only", "statement 3 is wrong"),
                         ("1, 2 and 3", "F12 opens the Save As dialog")],
        "Mail Merge sits on the Mailings tab, and Ctrl+Y both redoes and repeats the last action. F12 opens Save As, while Ctrl+P opens print options.",
        basis="Microsoft Office documented behaviour", lv="L3",
        doubt=(2, "Ctrl+Y repeat behaviour depends on whether the last action can be repeated"))
    k.o("What does Ctrl+] do to selected text in MS Word?",
        "Increases font size by 1 point", [("Decreases font size by 1 point", "that is Ctrl+["),
                                           ("Increases the paragraph indent", "that is Ctrl+M"),
                                           ("Inserts a pair of brackets", "it is a formatting shortcut")],
        "Ctrl+] enlarges the font by one point and Ctrl+[ reduces it by one point. Ctrl+Shift+> grows it to the next size in the list.",
        basis="Microsoft Office documented behaviour", lv="L3",
        doubt=(1, "bracket shortcuts can depend on keyboard layout"))
    k.o("The small toolbar above or below the ribbon that holds Save, Undo and Redo and can be adjusted by the user is the",
        "Quick Access Toolbar", [("Mini Toolbar", "this appears near selected text"),
                                 ("Status bar", "this sits at the bottom of the window"),
                                 ("Title bar", "this shows the document name")],
        "The Quick Access Toolbar keeps frequently used commands visible whatever ribbon tab is open. Users can add or remove commands from it.",
        basis="Microsoft Office documented behaviour", lv="L2", trap="The Mini Toolbar pops up beside selected text.")
    k.o("Which MS Word shortcut collapses or expands the ribbon?",
        "Ctrl+F1", [("Alt+F1", "this moves to the next field"),
                    ("Shift+F1", "this shows formatting details"),
                    ("F10", "this shows key tips for the ribbon")],
        "Ctrl+F1 hides the ribbon commands so only the tab names show, and pressing it again restores them. F10 or Alt displays key tips.",
        basis="Microsoft Office documented behaviour", lv="L3",
        doubt=(1, "Ctrl+F1 ribbon toggle long-standing since 2010; distractor descriptions simplified"))
    k.o("Pressing Shift+F3 on selected text in MS Word does what?",
        "Cycles its letter case", [("Opens the Font dialog box", "that is Ctrl+D"),
                                   ("Checks its spelling", "that is F7"),
                                   ("Saves it as AutoText", "that is Alt+F3")],
        "Shift+F3 cycles the selection through lowercase, UPPERCASE and capitalised words. The Font dialog opens with Ctrl+D.",
        basis="Microsoft Office documented behaviour", lv="L3", trap="Ctrl+D, not Shift+F3, opens the Font dialog.")
