from app.wordfix import fix_spacing

SYLLABUS = {"deadlock", "avoidance", "banker", "demand", "paging", "scheduling", "virtual", "machine", "container"}


def test_run_together_words_are_split():
    out = fix_spacing("8.Explain theBanker'salgorithmfordeadlockavoidancewithanexample.[12]", SYLLABUS)
    assert out == "8.Explain the Banker's algorithm for deadlock avoidance with an example.[12]"


def test_small_merges_and_boundaries():
    assert fix_spacing("5.What isdemandpaging?[2]", SYLLABUS) == "5.What is demand paging?[2]"
    # Once a line is run together, boundary rules apply too.
    assert fix_spacing("A doorsensormonitorsthebuzzer, processesP1=5 ms.Calculate", SYLLABUS).endswith(
        "processes P1=5 ms. Calculate"
    )


def test_text_that_is_mostly_spaced_is_not_touched():
    # Small slips in otherwise normal text are left as they are: fixing them
    # risks breaking real words, and they barely affect topic matching.
    text = "What isa container?Give two examples."
    assert fix_spacing(text, SYLLABUS) == text


def test_real_words_and_acronyms_are_left_alone():
    text = "Explain SSTF and LOOK scheduling. Describe segmentation and thrashing in a TLB."
    assert fix_spacing(text, SYLLABUS) == text


def test_one_ocr_typo_does_not_block_the_split():
    out = fix_spacing("Explain the Banker's aigorithmfordeadlock avoidance.", SYLLABUS)
    assert out == "Explain the Banker's aigorithm for deadlock avoidance."


def test_unknown_single_words_stay_whole():
    for word in ("monolithic", "microkernel", "spooling"):
        assert fix_spacing(f"Explain {word} briefly.", SYLLABUS) == f"Explain {word} briefly."


def test_plurals_of_known_words_stay_whole():
    assert fix_spacing("Explain virtual machines and containers.", SYLLABUS) == "Explain virtual machines and containers."


def test_well_spaced_ocr_text_is_left_alone():
    text = "Explain why SysTick is preferred. Determine the processor mode. A door sensor gives 1. Write statements to configure PA7."
    assert fix_spacing(text, SYLLABUS) == text
