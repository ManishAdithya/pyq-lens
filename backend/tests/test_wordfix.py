from app.wordfix import fix_spacing

SYLLABUS = {"deadlock", "avoidance", "banker", "demand", "paging", "scheduling", "virtual", "machine", "container"}


def test_run_together_words_are_split():
    out = fix_spacing("8.Explain theBanker'salgorithmfordeadlockavoidancewithanexample.[12]", SYLLABUS)
    assert out == "8.Explain the Banker's algorithm for deadlock avoidance with an example.[12]"


def test_small_merges_and_boundaries():
    assert fix_spacing("5.What isdemandpaging?[2]", SYLLABUS) == "5.What is demand paging?[2]"
    assert fix_spacing("What isa container?Give two examples.", SYLLABUS) == "What is a container? Give two examples."
    assert fix_spacing("processesP1=5,P2=3 ms.Calculate", SYLLABUS) == "processes P1=5,P2=3 ms. Calculate"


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
