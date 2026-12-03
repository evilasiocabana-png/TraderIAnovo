"""Passive filter observability: no market reads, recomputation or repairs."""
from datetime import datetime, timezone
import json
import math
import time
from pathlib import Path

VERSION = 'DEMO_GOLD_CLOSED_M5_V2'
NAME = 'Filtro de volatilidade do ouro — Demo e Real'


def evaluate(config, receipt, *, panel_pid=None, now=None, monotonic_now=None):
    now = now or datetime.now(timezone.utc)
    mono = time.monotonic() if monotonic_now is None else monotonic_now
    server_clock = receipt.get("clock_source") == "MT5_SEQUENCE_MONOTONIC_V1"
    def result(status, explanation):
        recovery = receipt.get('recovery') or {}
        corrected = None
        if (status == 'OK' and receipt.get('enabled') is True
                and receipt.get('state') in ('READY', 'PAUSED')
                and recovery.get('status') == 'CONFIRMED'):
            corrected = 'SIM'
            explanation += ' Reparo local do filtro confirmado; histórico reconciliado e falha atual removida.'
        elif status == 'FAIL' and recovery.get('status') in ('ATTEMPTED', 'FAILED'):
            explanation += ' Reparo local acionado; ainda sem recuperação confirmada. Bloqueio do ouro mantido.'
        return dict(name=NAME, status=status, explanation=explanation,
                    requested=config.get('enabled') is True, corrected=corrected, recovery=recovery,
                    observed_state=receipt.get('state'), observed_at=receipt.get('updated_at'),
                    action='Checagem passiva; não ativa, desativa, reinicia nem envia ordens. '
                           'A Demo filtra antes de compartilhar; a Real mantém TP um tick mais próximo.')
    enabled = config.get('enabled', False)
    if type(enabled) is not bool:
        return result('FAIL', 'Configuração do filtro inválida; não foi alterada automaticamente.')
    if not enabled:
        if receipt.get('enabled') is True:
            return result('PENDING', 'Desligamento solicitado; a última avaliação ainda indicava filtro ligado. '
                          'Aguardar confirmação da Demo, sem reaproveitar sinais descartados.')
        return result('OK', 'Filtro desligado na configuração. Não acrescenta veto de volatilidade às novas entradas. '
                      'Sinais anteriormente descartados não são reenviados.')
    if config.get('version') != VERSION or config.get('mode') != 'DEMO':
        return result('FAIL', 'Configuração não corresponde ao filtro na Demo antes do despacho paralelo.')
    if not receipt:
        return result('PENDING', 'Filtro solicitado ligado, mas ainda sem avaliação registrada na Demo. '
                      'Configuração salva não comprova ativação; aguardar a checagem periódica do ciclo Demo.')
    if receipt.get('version') != VERSION or receipt.get('config_updated_at') != config.get('updated_at'):
        return result('PENDING', 'A avaliação disponível não corresponde à configuração atual do filtro. '
                      'Aguardar evidência da Demo; não considerar ativo apenas por estar configurado.')
    if not panel_pid or receipt.get('pid') != panel_pid:
        return result('PENDING', 'Avaliação do filtro ainda não vinculada ao processo atual da Demo; '
                      'um registro anterior não confirma o processo atual.')
    try:
        if server_clock:
            elapsed = mono - float(receipt['periodic_monotonic_at'])
        else:
            stamp = datetime.fromisoformat(receipt['updated_at'])
            elapsed = (now - stamp).total_seconds()
    except (KeyError, ValueError, TypeError):
        elapsed = float('inf')
    if not 0 <= elapsed <= 180:
        return result('PENDING', 'Sem avaliação recente do filtro na Demo. A checagem periódica deve ocorrer mesmo sem '
                      'candidato; verificar continuidade do ciclo, sem assumir liberação atual.')
    state = receipt.get('state')
    if state == 'DATA_UNAVAILABLE' or receipt.get('error'):
        if server_clock:
            error = receipt.get('error')
            if error == 'Aguarda avanco do tick MT5 apos iniciar o filtro':
                return result('PENDING', 'Filtro aguarda dois ticks sucessivos do MT5 para confirmar fluxo após iniciar. '
                              'Não usa o relógio civil do Windows; novas entradas de ouro ainda retidas.')
            if error in ('Tick MT5 sem avanco recente', 'Tick MT5 regrediu; aguarda sequencia valida'):
                age = (receipt.get('quote') or {}).get('age_seconds')
                detail = f' Tempo sem avanço na leitura: {age:.1f} s.' if isinstance(age, (int, float)) and math.isfinite(age) else ''
                return result('FAIL', 'Fluxo de ticks do ouro sem avanço válido no MT5; novas entradas retidas.'
                              + detail + ' Limite sem avanço: 30 s, medidos por contador de duração independente '
                              'do relógio civil. Não é pausa por ATR; verificar conexão e sessão, sem reinício cego.')
        if receipt.get('error') == 'Relogio/tick XAUUSD sem confirmacao recente':
            quote = receipt.get('quote') or {}
            detail = 'Idade do tick ainda não registrada por esta versão do processo Demo.'
            try:
                tick_age = float(quote['age_seconds'])
                quote_age = now.timestamp() - float(quote['checked_at'])
                if not math.isfinite(tick_age) or not 0 <= quote_age <= 180:
                    raise ValueError('stale quote evidence')
                detail = (f'Na leitura do ciclo Demo, idade estimada do tick: {tick_age:.1f} s; '
                          'limite: 30 s. ' + ('Relógio incompatível; idade negativa não é cotação recente.'
                                             if tick_age < 0 else ''))
            except (KeyError, ValueError, TypeError, OverflowError):
                pass
            return result('FAIL', 'Cotação recente do ouro não confirmada; novas entradas XAUUSD '
                          'retidas na Demo antes do envio paralelo à Real. Não é pausa por ATR. '
                          + detail + ' Uma janela de 200 candles alinhada não comprova tick atual. '
                          'Verificar sessão do ativo e fluxo nativo antes de diagnosticar falha de leitura; '
                          'intervalo de negociação não se resolve reiniciando. Saídas existentes são independentes.')
        return result('FAIL', 'A Demo informou falha na evidência do filtro; o gate deve rejeitar novos sinais de ouro '
                      'antes de compartilhar. Verificar dados e registro; saídas existentes são independentes.')
    if receipt.get('enabled') is not True:
        return result('PENDING', 'Ligado na configuração, mas a avaliação da Demo ainda não confirmou o filtro ligado.')
    if server_clock:
        try:
            periodic = float(receipt['periodic_monotonic_at'])
            checked = float(receipt['checked_monotonic_at'])
            quote = receipt['quote']
            observed = float(quote['checked_monotonic_at'])
            progress = float(quote['progress_monotonic_at'])
            tick = float(quote['broker_tick_time'])
            current = float(receipt['current_m5_open'])
            expected = float(receipt['expected_closed_m5'])
            last = float(receipt['last_closed_m5'])
            if not all(math.isfinite(v) for v in (periodic,checked,observed,progress,tick,current,expected,last)):
                raise ValueError('Invalid market evidence')
            if not (0 <= mono-periodic <= 180 and checked <= periodic <= mono
                    and 0 <= mono-observed <= 30 and 0 <= mono-progress <= 30
                    and progress <= observed and current == int(tick//300)*300
                    and expected % 300 == 0 and expected < current and last == expected):
                raise ValueError('Stale market evidence')
        except (KeyError, ValueError, TypeError, OverflowError):
            return result('PENDING', 'Aguarda evidência atual do avanço dos ticks e do último M5 fechado no MT5. '
                          'Relógio civil do Windows não é usado para validar o candle; entrada revalida o fluxo.')
    else:
        try:
            periodic_age = now.timestamp() - float(receipt['periodic_checked_at'])
            if not 0 <= periodic_age <= 180:
                raise ValueError('Periodic evidence stale')
            last_closed = float(receipt['last_closed_m5_utc'])
            checked = float(receipt['checked_at'])
            expected = int(now.timestamp() // 300) * 300 - 300
            if not (math.isfinite(last_closed) and last_closed % 300 == 0
                    and last_closed <= expected and last_closed + 300 <= checked <= now.timestamp()):
                raise ValueError('Candle evidence invalid')
            if last_closed != expected:
                return result('PENDING', 'Aguarda avaliação do último M5 fechado. O ciclo pode estar em andamento; '
                              'o estado anterior não confirma liberação atual. A entrada revalida antes de enviar.')
        except (KeyError, ValueError, TypeError, OverflowError):
            return result('PENDING', 'Checagem periódica M5 ainda sem evidência atual válida. '
                          'Uma avaliação de entrada isolada não comprova acompanhamento sem candidato.')
    if state == 'PAUSED':
        try:
            atr, anchor = float(receipt['atr']), float(receipt['frozen_atr'])
            if not math.isfinite(atr) or not math.isfinite(anchor) or atr <= 0 or anchor <= 0:
                raise ValueError('invalid ATR')
        except (KeyError, ValueError, TypeError):
            return result('FAIL', 'Pausa registrada sem ATR válido; saúde do filtro não confirmada.')
        touched = 'Toque na SMA20 já registrado.' if receipt.get('sma_touched') else 'Ainda aguarda toque na SMA20.'
        return result('OK', 'Pausa por volatilidade confirmada na última avaliação da Demo: novos sinais de ouro, '
                      f'inclusive reforços, são retidos antes de compartilhar. {touched} '
                      f'ATR14 {atr:.4f}; limite de retomada {1.5*anchor:.4f}. '
                      'Posições e pendências existentes continuam sob a gestão normal.')
    if state == 'READY':
        return result('OK', 'Filtro ligado; checagem periódica confirmou o último M5 fechado, liberado para avaliar um novo sinal de ouro. ' +
                      ('Referência: candles/ticks do MT5 e duração monotônica, sem depender do relógio civil do Windows. ' if server_clock else '') +
                      'O sinal aprovado segue para as duas contas em paralelo; não reaproveita sinais bloqueados '
                      'nem comprova execução das ordens.')
    return result('PENDING', 'Estado do filtro não reconhecido; aguardar evidência válida da Demo.')


def observe(root, *, panel_pid=None, now=None):
    root = Path(root)
    runtime = root / '.traderia/runtime'
    try:
        config_path = runtime / 'gold_volatility_config.json'
        receipt_path = runtime / 'gold_volatility_status.json'
        config = json.loads(config_path.read_text(encoding='utf-8-sig')) if config_path.exists() else {}
        receipt = json.loads(receipt_path.read_text(encoding='utf-8-sig')) if receipt_path.exists() else {}
        if not isinstance(config, dict) or not isinstance(receipt, dict):
            raise ValueError('Objeto inválido')
        if config.get('enabled') is True:
            identity = json.loads((runtime / 'supervisor_config.json').read_text(encoding='utf-8-sig'))
            if (str(config.get('login')) != str(identity.get('login'))
                    or config.get('server') != identity.get('server')):
                raise ValueError('Identidade Demo divergente')
        return evaluate(config, receipt, panel_pid=panel_pid, now=now)
    except (OSError, ValueError, TypeError) as exc:
        return dict(name=NAME, status='FAIL', explanation='Não foi possível conferir a configuração/evidência '
                    'do filtro de ouro: ' + str(exc),
                    action='Verificar os arquivos do filtro; nenhuma alteração ou recuperação automática foi executada.')
