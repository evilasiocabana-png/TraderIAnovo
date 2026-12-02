from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from application.real_gold_volatility import VERSION


def app_source(loaded=True):
    state = {'gold_volatility_filter': {'version': VERSION, 'state': 'DISABLED'}} if loaded else {}
    return ('from dashboard.real_gold_volatility_controls import render_gold_volatility_controls\n'
            f'render_gold_volatility_controls({state!r}, True)')


def test_ui_default_off_and_only_explicit_submit_saves():
    with patch('dashboard.real_gold_volatility_controls.read_config', return_value={'enabled': False}), \
         patch('dashboard.real_gold_volatility_controls.set_enabled') as save:
        app = AppTest.from_string(app_source()).run()
        assert not app.exception and not app.checkbox[0].value
        app.checkbox[0].check().run()
        save.assert_not_called()
        app.button[0].click().run()
        assert not app.exception
        save.assert_called_once_with(True)


def test_ui_does_not_enable_old_worker():
    with patch('dashboard.real_gold_volatility_controls.read_config', return_value={'enabled': False}), \
         patch('dashboard.real_gold_volatility_controls.set_enabled') as save:
        app = AppTest.from_string(app_source(False)).run()
        app.checkbox[0].check().run()
        app.button[0].click().run()
        save.assert_not_called()
        assert app.warning


def test_ui_can_disable_even_without_recent_capability():
    with patch('dashboard.real_gold_volatility_controls.read_config', return_value={'enabled': True}), \
         patch('dashboard.real_gold_volatility_controls.set_enabled') as save:
        app = AppTest.from_string(app_source(False)).run()
        app.checkbox[0].uncheck().run()
        app.button[0].click().run()
        save.assert_called_once_with(False)
