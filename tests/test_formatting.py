from estw_client.formatting import format_dict, format_list, format_result


def test_format_result_empty_list():
    assert format_result([]) == "(leer)"


def test_format_result_list_of_dicts_renders_as_paragraphs():
    output = format_result([{"id": "1", "name": "A"}, {"id": "2", "name": "B"}])

    assert output == format_list([{"id": "1", "name": "A"}, {"id": "2", "name": "B"}])


def test_format_result_list_of_scalars():
    assert format_result(["a", "b"]) == "a\nb"


def test_format_result_single_dict_delegates_to_format_dict():
    assert format_result({"a": 1}) == format_dict({"a": 1})


def test_format_result_scalar_passthrough():
    assert format_result(42) == "42"
    assert format_result(None) == "None"


def test_format_list_numbers_items_and_shows_nested_fields():
    items = [
        {"id": "1", "customer": {"lastname": "Mustermann", "firstname": "Max"}},
        {"id": "2"},
    ]

    output = format_list(items)
    blocks = output.split("\n\n")

    assert blocks[0].startswith("[1]")
    assert "customer:" in blocks[0]
    assert "lastname: Mustermann" in blocks[0]
    assert blocks[1].startswith("[2]")


def test_format_dict_nested_dict_and_list():
    data = {
        "name": "Test",
        "address": {"city": "Erlangen", "zip": "91052"},
        "tags": ["a", "b"],
        "children": [{"id": 1}, {"id": 2}],
        "empty_dict": {},
        "empty_list": [],
    }

    output = format_dict(data)

    assert "name: Test" in output
    assert "address:" in output
    assert "  city: Erlangen" in output
    assert "tags: a, b" in output
    assert "children:" in output
    assert "[0]" in output and "[1]" in output
    assert "empty_dict: {}" in output
    assert "empty_list: []" in output
