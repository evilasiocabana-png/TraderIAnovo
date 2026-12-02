from unittest.mock import patch
from streamlit.testing.v1 import AppTest

SOURCE = 'from dashboard.demo_gold_volatility_controls import render_gold_volatility_controls\nrender_gold_volatility_controls()'


def test_ui_default_off_and_only_explicit_submit_saves():
    with patch('dashboard.demo_gold_volatility_controls.read_config', return_value={'enabled': False}), \
         patch('dashboard.demo_gold_volatility_controls.read_json', return_value={}), \
         patch('dashboard.demo_gold_volatility_controls.set_enabled') as save:
        app = AppTest.from_string(SOURCE).run()
        assert not app.exception and not app.checkbox[0].value
        assert 'Demo' in app.checkbox[0].label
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
