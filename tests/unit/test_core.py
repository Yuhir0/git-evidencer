from git_evidencer.core import generate_filename, format_to_pascal_case, get_month


def test_generate_filename():
    assert (
        generate_filename("2024-05", "Author", "Project") == "202405_Author_Project.png"
    )


def test_format_to_pascal_case():
    assert format_to_pascal_case("my-awesome-project") == "MyAwesomeProject"
    assert format_to_pascal_case("my_awesome_project") == "MyAwesomeProject"
    assert format_to_pascal_case("my awesome project") == "MyAwesomeProject"


def test_get_month():
    assert get_month("2024-05") == "2024-05"
