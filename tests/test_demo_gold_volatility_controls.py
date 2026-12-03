from unittest.mock import patch
from datetime import datetime, timezone
import pytest
from application.demo_gold_volatility import VERSION, TRIGGER_RULE
from streamlit.testing.v1 import AppTest

SOURCE = 'from dashboard.demo_gold_volatility_controls import render_gold_volatility_controls\nrender_gold_volatility_controls()'


def test_ui_default_off_and_only_explicit_submit_saves():
    with patch('dashboard.demo_gold_volatility_controls.read_config', return_value={'enabled': False}), \
         patch('dashboard.demo_gold_volatility_controls.read_json', return_value={}), \
         patch('dashboard.demo_gold_volatility_controls.set_enabled') as save:
        app = AppTest.from_string(SOURCE).run()
        assert not app.exception and not app.checkbox[0].value
        assert 'Demo' in app.checkbox[0].label
        assert any('em alta ou em baixa' in c.value for c in app.caption)
        app.checkbox[0].check().run()
        save.assert_not_called()
        app.button[0].click().run()
        assert not app.exception
        save.assert_called_once_with(True)
        assert any('nao confirma ativacao' in c.value for c in app.caption)


def test_ui_can_request_disable_without_restarting():
    with patch('dashboard.demo_gold_volatility_controls.read_config', return_value={'enabled': True}), \
         patch('dashboard.demo_gold_volatility_controls.read_json', return_value={}), \
         patch('dashboard.demo_gold_volatility_controls.set_enabled') as save:
        app = AppTest.from_string(SOURCE).run()
        app.checkbox[0].uncheck().run()
        app.button[0].click().run()
        save.assert_called_once_with(False)


@pytest.mark.parametrize('marker,expected', [
    (TRIGGER_RULE,'carregada pelo processo Demo'),
    (None,'ainda sem confirmacao no processo Demo')
])
def test_ui_requires_new_runtime_rule_evidence(marker, expected):
    stamp = datetime.now(timezone.utc).isoformat()
    config = dict(enabled=True, updated_at=stamp)
    observed = dict(version=VERSION, updated_at=stamp, config_updated_at=stamp,
                    trigger_rule=marker, state='READY')
    with patch('dashboard.demo_gold_volatility_controls.read_config',return_value=config), \
         patch('dashboard.demo_gold_volatility_controls.read_json',return_value=observed):
        app = AppTest.from_string(SOURCE).run()
        assert not app.exception
        assert any(expected in c.value for c in app.caption)
