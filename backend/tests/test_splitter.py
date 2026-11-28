from app.splitter import extract_marks, split_questions


def numbers(qs):
    return [q.number for q in qs]


def test_header_is_dropped_and_simple_numbering_works():
    text = """
    XYZ UNIVERSITY
    B.Tech Semester Examination 2023
    Time: 3 Hours                Max. Marks: 70
    Note: Answer any FIVE questions. All questions carry equal marks.
    1. Explain the different states of a process with a neat diagram. [10]
    2. What is a deadlock? Explain the necessary conditions for deadlock. (10 Marks)
    3) Compare paging and segmentation.
    10M
    """
    qs = split_questions(text)
    assert numbers(qs) == ["1", "2", "3"]
    assert qs[0].marks == 10 and qs[0].text.endswith("neat diagram.")
    assert qs[1].marks == 10
    assert "Max" not in " ".join(q.text for q in qs)


def test_q_prefix_and_sub_parts_get_stem_as_context():
    text = """
    Q1. Consider the following set of processes with burst times in ms:
    P1 10, P2 5, P3 8
    a) Draw the Gantt chart for FCFS and SJF scheduling. (6)
    b) Calculate the average waiting time for each. (4)
    Q.2 a) Define a semaphore. [2]
    b) Explain the dining philosophers problem. [8]
    """
    qs = split_questions(text)
    assert numbers(qs) == ["1(a)", "1(b)", "2(a)", "2(b)"]
    assert "Consider the following set of processes" in qs[0].context
    assert qs[0].marks == 6 and qs[1].marks == 4
    assert qs[2].text == "Define a semaphore." and qs[2].marks == 2


def test_combined_number_and_letter():
    text = """
    1(a) Explain the working of a TLB with a diagram. 5M
    (b) What is thrashing? How can it be prevented? 5M
    2. a) Explain the bankers algorithm. CO3 L2 10
    """
    qs = split_questions(text)
    assert numbers(qs) == ["1(a)", "1(b)", "2(a)"]
    assert qs[2].marks == 10
    assert "CO3" not in qs[2].text


def test_parts_and_or_choices():
    text = """
    PART A (10 x 2 = 20 Marks)
    1. Define kernel.
    2. What is a system call?
    PART B (5 x 10 = 50 Marks)
    11. Explain demand paging in detail.
    OR
    12. Describe the page replacement algorithms with an example.
    """
    qs = split_questions(text)
    assert numbers(qs) == ["1", "2", "11", "12"]
    assert qs[0].section == "Part A" and qs[2].section == "Part B"


def test_numbered_list_inside_a_question_is_not_a_new_question():
    text = """
    5. Explain the following page replacement algorithms:
    1. FIFO 2. LRU 3. Optimal
    6. What is a file system?
    """
    qs = split_questions(text)
    assert numbers(qs) == ["5", "6"]
    assert "FIFO" in qs[0].text


def test_roman_sub_sub_parts_stay_inside_letter_part():
    text = """
    3. a) Explain the following:
    (i) Process control block
    (ii) Context switch
    b) What is a thread?
    """
    qs = split_questions(text)
    assert numbers(qs) == ["3(a)", "3(b)"]
    assert "(ii) Context switch" in qs[0].text


def test_roman_parts_without_letters_are_sub_parts():
    text = """
    4. Write short notes on:
    (i) Spooling and its uses
    (ii) Direct memory access
    """
    qs = split_questions(text)
    assert numbers(qs) == ["4(i)", "4(ii)"]


def test_number_on_its_own_line_from_table_layouts():
    text = """
    1
    Explain the producer consumer problem using semaphores.
    10
    2
    What is a race condition? Give an example.
    5
    """
    qs = split_questions(text)
    assert numbers(qs) == ["1", "2"]
    assert [q.marks for q in qs] == [10, 5]


def test_extract_marks_variants():
    assert extract_marks("Explain paging. (5+5)") == ("Explain paging.", 10.0)
    assert extract_marks("Explain paging. [CO2] [BL3] [8 Marks]") == ("Explain paging.", 8.0)
    assert extract_marks("Explain paging") == ("Explain paging", None)
    # A value that is part of the question is not marks.
    assert extract_marks("Find the page faults for 3 frames")[1] is None


# Real OCR output from a photographed ARM Cortex-M4 paper (pages out of order).
OCR_PAGES_OUT_OF_ORDER = """Design and developan embedded application using anARM Cortex M4microcontroller to simulate a petrol pump fuellevel indicator. [10Marks][CO4][L3] --Endof Ouestion P a per-- B.Tech. END-SEMESTERExamination Semester 6 AMRITAPURI Academic Year(2025-2026) Rol No. H3 Q1.Write a short note describing the relationship between R14and R15in anARMCortex- [5Marks|[CO1][L2)] M4 process or with suitable diagram. Q2.Write anARMassembly program to check whether a number stored in register Ro lies between 0and 50. [5Marks|[CO1][L3] Q4.Describe how the configuration values in each line of the following USART2 initialization program are derived. [10Marks][CO2][L2] Q5.Write the register configuration steps required to initialize the SPI peripheral. [4Marks"""


def test_ocr_paper_with_midline_numbers_and_end_marker():
    qs = split_questions(OCR_PAGES_OUT_OF_ORDER)
    assert numbers(qs) == ["1", "2", "4", "5"]
    assert qs[0].text.startswith("Write a short note describing the relationship between R14")
    assert "END-SEMESTER" not in " ".join(q.text for q in qs)
    assert [q.marks for q in qs[:3]] == [5, 5, 10]


def test_ocr_bracket_mixups_still_give_marks():
    qs = split_questions(
        "3. What is a monitor? {2}\n4. What is a container? [2}\n5. Explain the Banker's algorithm. [12}"
    )
    assert [q.marks for q in qs] == [2, 2, 12]
    assert qs[1].text == "What is a container?"


def test_ocr_misread_question_numbers():
    text = (
        "QI. Draw a neat block diagram of an embedded system. [6 Marks] [CO1] [L2]\n"
        "Q2. Calculate the bit-band alias address. [4 Marks] [CO1] [L3]\n"
        "Qs. What is the purpose of the BIC instruction? [5 Marks] [CO1] [L2]\n"
        "06. Assume that R0=0x200D and registers R4-R6 must be stored. [2 Marks] [CO1] [L3]"
    )
    qs = split_questions(text)
    assert numbers(qs) == ["1", "2", "5", "6"]
    assert [q.marks for q in qs] == [6, 4, 5, 2]


def test_marks_line_before_the_last_line_of_a_question():
    # OCR put the right-hand marks column before the question's last line.
    text = (
        "4. With the help of a neat diagram, explain the role of the link register in exception or interrupt\n"
        "[6 Marks] [CO1] [L2]\n"
        "handling in ARM Cortex-M4 processors."
    )
    (q,) = split_questions(text)
    assert q.marks == 6
    assert q.text.endswith("interrupt handling in ARM Cortex-M4 processors.")


def test_ambiguous_ocr_numbers_follow_the_sequence():
    text = (
        "Q7. A simple LED control system is to be designed. [5 Marks]\n"
        "Qs. Calculate the hexadecimal mask value for PA5. [5 Marks]\n"
        "Q9. Write a program for a seven-segment display. [7 Marks]"
    )
    assert numbers(split_questions(text)) == ["7", "8", "9"]
    assert numbers(split_questions("Q4. Explain the link register. [6]\nQs. What is BIC? [5]")) == ["4", "5"]


def test_theory_of_computation_layouts():
    # From real TOC papers: grammars, "6." read for "b.", "3:" with no space,
    # and a hand-ticked "4." that OCR read as just ".".
    text = (
        "1. Explain the purpose of a dead state in a DFA. [5 Marks] [CO1] [BTL1]\n"
        "2. a. Identify the language generated by the following grammar.\n"
        "S→aA|bB\n"
        "B→bB|aD\n"
        "6. Identify the languages of the regular expressions as the set of strings.\n"
        "i. (a+b)(b+ ε)c\n"
        "ii. (a+ba)* [3+2 marks] [CO1][BTL2]\n"
        "3:Explain the logic for designing a multitape Turing Machine.\n"
        "[5 Marks][CO3][BTL2]\n"
        ". Design the minimal DFA to recognize all binary numbers with even number of zeros.\n"
        "[5 Marks][CO1][BTL3]\n"
        "End of Question Paper"
    )
    qs = split_questions(text)
    assert numbers(qs) == ["1", "2(a)", "2(b)", "3", "4"]
    assert "S→aA|bB" in qs[1].text
    assert [q.marks for q in qs] == [5, 3, 2, 5, 5]
    assert "BTL" not in " ".join(q.text for q in qs)


def test_grammar_lines_are_not_parts_but_sentences_with_arrows_are():
    text = (
        "Q4. Convert the following CFG to Chomsky Normal Form. [10 Marks]\n"
        "S → aSb | ABc | C\n"
        "(1) A → a\n"
        "(2) B → bB | ε\n"
        "Q5. An STM32 system uses SysTick polling.\n"
        "a) For SysTick->CTRL = 0x5, identify the ENABLE bit. [3 Marks]\n"
        "b) Calculate the reload value. [3 Marks]"
    )
    assert numbers(split_questions(text)) == ["4", "5(a)", "5(b)"]


def test_question_before_the_first_readable_number_is_kept():
    # The first question's number was ticked over; numbering is readable from Q3.
    text = (
        "Duration - 2 Hours Maximum Marks-50\n"
        "Instruction : Answer all questions.\n"
        ". Consider a lexical analyzer with the following token specifications. [2 marks][CO1][L2]\n"
        "The following grammar with starting symbol E generates bitwise expressions. [2 marks][CO1][L3]\n"
        "3. Consider the following context-free grammar and its parse table. [4 marks][CO2][L3]\n"
        "4. Which among the following grammars are ambiguous? [4 marks][CO2][L3]"
    )
    assert numbers(split_questions(text)) == ["1", "2", "3", "4"]


def test_loose_numbering_styles():
    for style in ("({n}) ", "{n}: ", "{n} "):
        text = "\n".join(style.format(n=n) + f"Explain topic number {n} in detail. [5 Marks]" for n in (1, 2, 3))
        assert numbers(split_questions(text)) == ["1", "2", "3"], style
    # Data lines that start with a number are not questions.
    text = "1 Explain the box plot. [5 Marks]\n12, 15, 18, 20 are the values.\n2 Explain the IQR. [5 Marks]"
    assert numbers(split_questions(text)) == ["1", "2"]


# Real OCR of a paper whose printed numbers were struck through by hand:
# "1." and "4." came out as ".", 2 and 3 lost their dots, 5-10 vanished.
STRUCK_NUMBERS = """B.Tech. Mid-Term (Missed) Examination
Semester 7-CSE (Academic Year 2026-2027)
Duration-2 Hours Maximum Marks - 50
Roll o.
. A univerity combines aendance records from its campus system and examination records from
its academic management system. Recommend an appropriate solution for each problem.
[4 Marks] [CO1] [L3 - Apply]
a) The same student appears twice because two different student-ID formats were used.
b) Attendance is recorded as 0.85 in one system and 85% in another.
2 A dataset contains customer satisfaction ratings recorded as Poor, Fair, Good, and Excellent.
Recommend a suitable encoding technique. [5 Marks] [CO1] [L2 - Understand]
. A manufacturing unit records the following machine operating temperatures (C): 64, 66, 65,
67, 63, 68, 66, 65, 102. The mean is 68.44 C. [2+t-2 Marks] [CO2] [L3 - Apply 1
a) Calculate the Z-score of the reading 102 C
b) Using the criterion (Z> 2), determine whether this reading should be flagged.
c) Explain why the analyst should investigate the reading before deleting it.
Page 1 of 2
Compare Feature selection and feature extraction with respect to their objectives and the
operations performed. Illustrate each with a suitable example. [6 marks] [CO2] [L3 - Apply ]
The following are the daily sales values (in units) recorded by a store:[2+2+1 Marks] [CO 2] [L2]
12, 18, 21, 25, 27, 31, 35, 38, 42, 48
a) Divide the data into 5 equal-frequency bins.
b) Perform smoothing by bin means for each bin.
c) State how the resulting bins can be represented effectively using a suitable data visualization
technique.
A supermarket collects data about customer purchases. Explain how data science can be used.
Describe the major stages involved in converting the collected data into insights.
[5 Marks] [CO1] [1.2 - Understand ]
--End of Question Paper-"""


def test_questions_found_when_printed_numbers_are_unreadable():
    qs = split_questions(STRUCK_NUMBERS)
    assert numbers(qs) == ["1(a)", "1(b)", "2", "3(a)", "3(b)", "3(c)", "4", "5(a)", "5(b)", "5(c)", "6"]
    marks = {q.number: q.marks for q in qs}
    # "[2+t-2 Marks]" is 2+1+2, shared out over the three parts.
    assert [marks["3(a)"], marks["3(b)"], marks["3(c)"]] == [2, 1, 2]
    assert [marks["5(a)"], marks["5(b)"], marks["5(c)"]] == [2, 2, 1]
    assert marks["2"] == 5 and marks["4"] == 6 and marks["6"] == 5
    assert qs[0].context.startswith("A univerity combines")


def test_numbered_papers_are_not_renumbered_by_the_fallback():
    text = "Q1. Explain paging. [5 Marks]\nQ2. What is a TLB? [2 Marks]\nQ4. Explain thrashing. [3 Marks]"
    assert numbers(split_questions(text)) == ["1", "2", "4"]


def test_misread_roman_parts_are_renumbered():
    text = (
        "Q6. Assume that R0 = 0x200D and registers R4-R6 are stored.\n"
        "(1) State the single ARM instruction used. [2 Marks]\n"
        "(i) Determine the final value of R0. [1 Mark]\n"
        "() Draw the block copy view. [2 Marks]"
    )
    qs = split_questions(text)
    assert numbers(qs) == ["6(i)", "6(ii)", "6(iii)"]
    assert [q.marks for q in qs] == [2, 1, 2]


def test_handwritten_margin_number_before_a_part():
    # A teacher's "5" in the margin, read by OCR at the start of part b).
    text = (
        "2. An STM32F446RE-based system uses SysTick polling.\n"
        "a) Explain why SysTick is preferred over a delay loop. [3 Marks]\n"
        "5 b) Calculate the reload value for a 1 ms SysTick period. [3 Marks]\n"
        "c) Explain the purpose of LOAD, VAL and CTRL. [4 Marks]\n"
        "3. An embedded system is running its main program.\n"
        "a) Describe the operations the processor performs. [4 Marks]"
    )
    assert numbers(split_questions(text)) == ["2(a)", "2(b)", "2(c)", "3(a)"]


def test_slash_numbering_and_c_read_as_e():
    text = (
        "1/ a) Register R0 holds 0x20000000. Determine the final contents. [6 Marks]\n"
        "b) Trace the instruction sequence. [4 Marks]\n"
        "e) Explain the C flag. [2 Marks]"
    )
    assert numbers(split_questions(text)) == ["1(a)", "1(b)", "1(c)"]
