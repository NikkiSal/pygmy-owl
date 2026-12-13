from pygmy_owl.importer import load_bookmarks_file


def test_messy_file_keeps_good_and_reports_bad():
    bookmarks, problems = load_bookmarks_file("data/messy_bookmarks.json")

    assert len(bookmarks) == 2
    assert [b.author for b in bookmarks] == ["deadline_daemon", "nyc_eats_bot"]
    assert len(problems) == 2
    assert "#2" in problems[0]
