import pytest

from typing_cua.model import parse_draft, search_body


def test_reordered_keywords_preserve_only_observed_input_terms():
    draft = parse_draft('{"query":"学习效率 提高"}', '有什么方法提高学习效率', 'test')
    assert draft.query == '学习效率 提高'
    with pytest.raises(ValueError):
        parse_draft('{"query":"学习效率 答案"}', '有什么方法提高学习效率', 'test')


def test_one_character_cannot_replace_a_complete_question():
    with pytest.raises(ValueError):
        parse_draft('{"query":"有"}', '有什么方法提高学习效率', 'test')
    assert parse_draft('{"query":"北"}', '请搜索一下北', 'test').query == '北'


def test_control_only_input_is_not_a_search_topic():
    assert parse_draft('{"query":"搜索一下"}', '搜索一下', 'test').query is None


def test_structured_topic_is_kept_first_and_cannot_invent_terms():
    result = parse_draft('{"topic":"学习效率","terms":["提高"]}', '有什么方法提高学习效率', 'test')
    assert result.query == '学习效率 提高'
    with pytest.raises(ValueError):
        parse_draft('{"topic":"学习效率","terms":["药物"]}', '有什么方法提高学习效率', 'test')


def test_explicit_search_scope_does_not_strip_entity_names():
    assert search_body('背景描述 搜一下如何提高学习效率') == '如何提高学习效率'
    assert search_body('请搜索北京天气') == '北京天气'
    assert search_body('搜索算法有哪些') == '搜索算法有哪些'
    assert parse_draft('{"entity":"学习效率","terms":["提高"]}', '提高学习效率', 'test').query == '学习效率 提高'


def test_object_need_preserves_source_terms_without_repeating_them():
    assert parse_draft('{"object":"学习效率","need":"提高"}', '有什么方法提高学习效率', 'test').query == '学习效率 提高'
    assert parse_draft('{"object":"北京的天气","need":"天气"}', '北京的天气', 'test').query == '北京的天气'
    assert parse_draft('{"object":null,"need":null}', '你好', 'test').query is None
    with pytest.raises(ValueError):
        parse_draft('{"object":"学习效率","need":"药物"}', '提高学习效率', 'test')
