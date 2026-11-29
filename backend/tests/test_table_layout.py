"""Papers laid out as a ruled table: | Qn No. | question | Marks | CO | BT Level |.

OCR reads each row's Marks/CO/Level cells onto the end of the question's first
line, and often misses the thin number in the "Qn No." column. The questions
below are made up, in that layout, with the OCR slips seen on real papers.
"""

from app.splitter import split_questions


def marks_of(qs):
    return {q.number: q.marks for q in qs}


TABLE_PAPER = """Model University
B. Tech. Degree Examination - December 2025
Duration : 3 Hours Maximum: 78 Marks
Qn No. Marks CO BT Level
A force of 100 N is applied to the end of a spanner as shown 12 CO1 L3
in Fig.1. Find the moment of the force about the bolt.
(i) Angle that gives the largest moment.
(ii) Value of that largest moment.
Two identical spheres rest in a smooth channel. Find the 12 CO1 L2
reactions at the walls and the floor.
3 (a) Compare point loads and distributed loads acting on 6 CO2 L1
a beam. 10 L3
(b) Determine the support reactions of the beam shown in fig.3.
4 (a) Write the steady flow energy equation for a nozzle. 8 CO3 L2
(b) A compressor takes in air at 1 bar and delivers it at 12 L3
8 bar. Find the power required.
5 A gas is compressed in a closed system following the law 18 CO3 L4
pV = constant. Find the work done and the heat transferred.
"""


def test_table_rows_become_questions_with_their_marks():
    qs = split_questions(TABLE_PAPER)
    m = marks_of(qs)
    # Questions 1 and 2 lost their numbers; the marks cells start them.
    assert [q.number for q in qs] == ["1(i)", "1(ii)", "2", "3(a)", "3(b)", "4(a)", "4(b)", "5"]
    assert m["2"] == 12
    assert m["1(i)"] == m["1(ii)"] == 6  # 12 for the question, shared by its parts
    # "a beam. 10 L3" is part (b)'s row, read onto (a)'s second line.
    assert m["3(a)"] == 6 and m["3(b)"] == 10
    assert m["4(a)"] == 8 and m["4(b)"] == 12
    # "5 A gas ...": a one-letter first word after the number.
    assert m["5"] == 18
    assert sum(m.values()) == 78


def test_table_cells_are_removed_from_the_text():
    qs = {q.number: q.text for q in split_questions(TABLE_PAPER)}
    assert qs["3(a)"] == "Compare point loads and distributed loads acting on a beam."
    for text in qs.values():
        assert "CO1" not in text and "CO2" not in text and " L3" not in text


def test_table_ocr_slips():
    text = """Qn No. Marks CO BT Level
I A lamp of weight 40 N hangs from two wires as shown in fig.1. 6 C01 L3
Find the tension in each wire.
2 How is a free body diagram used to analyse equilibrium? 4 CO1 L2
3 (a) Explain the types of supports used for beams. 4 L1
(b) Find the reactions of the simply supported beam in fig.3. 10 CO2 L2
(i) Zeroth law of thermodynamics
(ii) Path and point functions
(b) A gas expands reversibly following pV^1.4 = C until its 10 L3
volume doubles. Find the work done.
5 4
work in a cyclic process? Explain with an example.
(bA heat pump is driven by a reversible heat engine working 10 CO4 13
between 800°C and 50°C. Find the heat supplied.
"""
    m = marks_of(split_questions(text))
    assert m["1"] == 6  # "I" read for the number 1
    assert m["2"] == 4
    assert m["3(a)"] == 4 and m["3(b)"] == 10
    # A second "(b)": the next question's number was lost with its (a) line.
    assert m["4(b)"] == 10
    # "5 4": the row's number and marks cells, its "(a)" label lost.
    assert m["5(a)"] == 4 and m["5(b)"] == 10


def test_page_starting_mid_question():
    text = """(iv) Show that the net heat equals the net work for the cycle.
6 A refrigerator is kept at 5°C and its door is opened 20 times a day. 10 CO4 L3
Find the monthly electricity bill.
7 (a) Define heat engine and heat pump with neat sketches. 5 CO4 L2
(b) A Carnot heat pump takes heat from a reservoir at 2°C and 10 L3
supplies it at 55°C. Find its COP.
"""
    assert marks_of(split_questions(text)) == {"6": 10, "7(a)": 5, "7(b)": 10}


def test_marks_cell_on_a_rows_second_line():
    text = """Qn No. Marks CO BT Level
1 (a) Explain internal energy and heat transfer. 5 CO3 L1
(b) A gas goes through a cycle of three processes starting at
p1 = 1 bar and V1 = 1.5 m3. The processes are as 10
follows: compression, then heating at constant volume.
2 A gas at a pressure of 15 bar is expanded to 4 times its 10 CO3 L2
volume. Find the work done.
"""
    m = marks_of(split_questions(text))
    assert m == {"1(a)": 5, "1(b)": 10, "2": 10}


def test_ordinary_papers_are_not_treated_as_tables():
    # Bracketed tags at the end of each question: the usual layout.
    text = """1. Explain paging with a neat diagram. [10 Marks] [CO2] [L2]
2. a) What is a deadlock? [4 Marks] [CO3] [L1]
b) Explain the Banker's algorithm. [6 Marks] [CO3] [L3]
"""
    assert marks_of(split_questions(text)) == {"1": 10, "2(a)": 4, "2(b)": 6}


def test_marks_after_the_last_part_are_the_whole_questions():
    text = """1. Answer the following:
a) Define a process.
b) Define a thread.
c) Give one difference between them. [6 Marks]
2. Explain paging. [4 Marks]
"""
    m = marks_of(split_questions(text))
    assert m["1(a)"] == m["1(b)"] == m["1(c)"] == 2
    assert m["2"] == 4


def test_parts_with_their_own_marks_keep_them():
    text = """1. a) Define a process. [2 Marks]
b) Define a thread. [2 Marks]
c) Give one difference between them. [6 Marks]
"""
    assert marks_of(split_questions(text)) == {"1(a)": 2, "1(b)": 2, "1(c)": 6}
