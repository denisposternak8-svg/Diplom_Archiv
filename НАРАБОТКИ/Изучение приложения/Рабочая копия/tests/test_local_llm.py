import pytest
from app.core.local_llm_extractor import LocalLLMExtractor


def response(content, reason="stop"):
    return {"choices": [{"message": {"content": content}, "finish_reason": reason}]}


def test_valid_and_explicitly_missing_function():
    assert LocalLLMExtractor.parse_response(response('{"technical_function":"охлаждение двигателя"}')) == "охлаждение двигателя"
    assert LocalLLMExtractor.parse_response(response('{"technical_function":""}')) == ""


@pytest.mark.parametrize("content,reason", [
    ('{"technical_function":"охлаждение"}', 'length'),
    ('техническая функция: охлаждение', 'stop'),
    ('{"technical_function":null}', 'stop'),
    ('{"technical_function":"x", "invented":true}', 'stop'),
    ('[]', 'stop'),
])
def test_invalid_response_is_not_a_measurement(content, reason):
    with pytest.raises(ValueError):
        LocalLLMExtractor.parse_response(response(content, reason))


def test_empty_and_oversized_input():
    model = LocalLLMExtractor()
    assert model.extract("  ") == ""
    with pytest.raises(ValueError):
        model.extract("a" * 6501)
