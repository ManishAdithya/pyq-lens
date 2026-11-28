from app.pages import drop_overlap_duplicates, order_pages, similarity
from app.splitter import ParsedQuestion, split_questions

PAGE_1 = "B.Tech END-SEMESTER Examination\nRoll No. H3 Q1.Write a short note on R14 and R15. [5Marks][CO1][L2]\nQ2.Write an ARM assembly program to compare two numbers. [5Marks][CO1][L3]"
PAGE_2 = "Q3.Explain the DAC data holding register. [5Marks][CO2][L3]\nQ4.Describe the USART2 initialization. [10Marks][CO2][L2]"
PAGE_LAST = "Q9.Design an embedded application to simulate a petrol pump fuel level indicator. [10Marks][CO4][L3]\n--End of Question Paper--"


def test_pages_are_put_in_question_order():
    pages, changed = order_pages([PAGE_LAST, PAGE_2, PAGE_1])
    assert changed
    assert pages == [PAGE_1, PAGE_2, PAGE_LAST]
    qs = split_questions("\n".join(pages))
    assert [q.number for q in qs] == ["1", "2", "3", "4", "9"]


def test_order_kept_when_already_right():
    pages, changed = order_pages([PAGE_1, PAGE_2, PAGE_LAST])
    assert not changed and pages == [PAGE_1, PAGE_2, PAGE_LAST]


def test_overlapping_photos_do_not_duplicate_questions():
    # Real OCR readings of the same question from two overlapping photos.
    a = "Withthehlpofaeatdiagamxpainterolofthlinkregisteriexceptinorinrut handling inARMCortex-M4process ors."
    b = "Withthelpofaneatdiagramexplaintheoleofthelinkregisterinxcetinorintrupt handling in ARM Cortex-M4 processors."
    assert similarity(a, b) >= 0.4
    qs = [ParsedQuestion("6", a, marks=5), ParsedQuestion("7", "Explain SPI."), ParsedQuestion("6", b)]
    kept, dropped = drop_overlap_duplicates(qs)
    assert dropped == 1
    assert [q.number for q in kept] == ["6", "7"]
    assert kept[0].text == b and kept[0].marks == 5


def test_different_questions_with_same_number_are_kept():
    qs = [ParsedQuestion("5", "Explain the SPI protocol."), ParsedQuestion("5", "Compare UART and I2C buses.")]
    kept, dropped = drop_overlap_duplicates(qs)
    assert dropped == 0 and len(kept) == 2
