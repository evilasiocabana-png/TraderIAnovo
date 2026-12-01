"""Read-only RAM/guard observation; never restarts or pauses a trading process."""
from datetime import datetime, timezone
from pathlib import Path
import os
import math

from application.system_supervisor import age, read_json


def _option(args, name, default=None):
    lowered = [str(x).lower() for x in args]
    try:
        return args[lowered.index(name.lower())+1]
    except (ValueError, IndexError):
        return default


def _path(value):
    return os.path.normcase(os.path.abspath(str(value).strip('"')))


def processes(root, *, psutil_module=None):
    if psutil_module is None:
        import psutil as psutil_module
    panels, guards = [], []
    for proc in psutil_module.process_iter(['pid', 'name']):
        try:
            name = (proc.info['name'] or '').lower()
            if name not in ('powershell.exe', 'pwsh.exe', 'python.exe', 'pythonw.exe'):
                continue
            args = proc.cmdline() or []
            if (name in ('powershell.exe', 'pwsh.exe') and
                _path(_option(args, '-File', '')) == _path(root/'scripts/traderianovo_ram_guard.ps1') and
                int(_option(args, '-Port', 8532)) == 8532):
                guards.append(dict(pid=proc.pid, created_at=proc.create_time(),
                                   limit_mb=int(_option(args, '-MemoryLimitMB', 1600))))
            if name not in ('python.exe', 'pythonw.exe') or 'streamlit' not in args:
                continue
            script = args[args.index('run')+1] if 'run' in args else ''
            cwd = Path(proc.cwd())
            if (_path(cwd/script) == _path(root/'dashboard_app.py') and
                str(_option(args, '--server.port')) == '8532'):
                panels.append(dict(pid=proc.pid, created_at=proc.create_time(),
                                   rss_mb=round(proc.memory_info().rss/1024**2, 2)))
        except (psutil_module.NoSuchProcess, psutil_module.AccessDenied, ValueError, IndexError):
            continue
    return panels, guards


def evaluate(panels, guards, heartbeat, *, cycle_at=None, server_ok=False, previous=None, now=None):
    now = now or datetime.now(timezone.utc)
    previous = previous or {}
    result = dict(updated_at=now.isoformat(), checks=[], panel=None, guard=None)
    def add(name, status, explanation):
        result['checks'].append(dict(name=name, status=status, explanation=explanation))
    if len(panels) != 1:
        add('Memória do painel', 'FAIL', f'Esperado um painel identificado; encontrados {len(panels)}. Consumo não confirmado.')
    else:
        result['panel'] = panel = panels[0]
        limit = guards[0]['limit_mb'] if len(guards) == 1 else None
        if limit is None or limit <= 0:
            add('Memória do painel', 'PENDING', f"{panel['rss_mb']:.0f} MB; limite da proteção ativa não confirmado.")
        else:
            result['limit_mb'] = limit
            rss = panel['rss_mb']
            status = 'FAIL' if rss >= limit else 'PENDING' if rss >= .8*limit else 'OK'
            text = f'{rss:.0f} MB de {limit} MB; aviso preventivo a partir de {limit*.8:.0f} MB.'
            old_panel = previous.get('panel') or {}
            elapsed = age(previous.get('updated_at'), now)
            if (old_panel.get('pid') == panel['pid'] and old_panel.get('created_at') == panel['created_at']
                and 0 < elapsed <= 180 and 'rss_mb' in old_panel):
                delta = round(rss-old_panel['rss_mb'], 2)
                result.update(delta_mb=delta, interval_seconds=round(elapsed, 1))
                text += f' Variação desde a checagem anterior: {delta:+.0f} MB.'
            add('Memória do painel', status, text)
    guard_ok = False
    if len(guards) != 1:
        add('Proteção automática de memória', 'FAIL', f'Esperada uma proteção ativa; encontradas {len(guards)}.')
    else:
        result['guard'] = guard = guards[0]
        try:
            started = datetime.fromisoformat(heartbeat['guard_started_at']).timestamp()
            identity = heartbeat.get('version') == 1 and heartbeat.get('guard_pid') == guard['pid'] and abs(started-guard['created_at']) <= 1
        except (ValueError, KeyError, TypeError):
            identity = False
        if not identity:
            add('Proteção automática de memória', 'PENDING', 'Processo ativo, mas ainda sem registro válido desta instância.')
        elif not 0 <= age(heartbeat.get('updated_at'), now) <= 180:
            add('Proteção automática de memória', 'FAIL', 'Proteção sem sinal de atividade recente; processo aberto não comprova funcionamento.')
        elif not 0 <= age(heartbeat.get('last_completed_at'), now) <= 180:
            status = 'PENDING' if now.timestamp()-guard['created_at'] <= 180 else 'FAIL'
            add('Proteção automática de memória', status, 'Aguardando checagem concluída pela proteção; não basta ter iniciado.')
        elif heartbeat.get('memory_limit_mb') != guard['limit_mb']:
            add('Proteção automática de memória', 'FAIL', 'Limite registrado diverge do processo ativo.')
        elif result['panel'] and heartbeat.get('tracked_process_id') != result['panel']['pid']:
            add('Proteção automática de memória', 'PENDING', 'A proteção ainda não confirmou acompanhamento do painel atual.')
        else:
            guard_ok = True
            add('Proteção automática de memória', 'OK', 'Processo identificado e checagem recente concluída. Consumo medido separadamente pelo supervisor.')
        if identity:
            result['heartbeat_at'] = heartbeat.get('updated_at')
            result['guard_last_completed_at'] = heartbeat.get('last_completed_at')
            attempt = heartbeat.get('recovery_attempt')
            if attempt:
                recovery = dict(attempt, status='PENDING')
                old = previous.get('recovery') or {}
                panel = result['panel']
                attempted = attempt.get('attempted_at')
                if old.get('attempted_at') == attempted and old.get('status') == 'CONFIRMED':
                    recovery = old
                elif (panel and guard_ok and server_ok and
                      panel['pid'] != attempt.get('previous_process_id') and
                      math.isfinite(age(attempted, now)) and 0 <= age(attempted, now) and
                      age(attempted, datetime.fromtimestamp(panel['created_at'], timezone.utc)) >= 0 and
                      0 <= age(cycle_at, now) <= 180 and
                      datetime.fromisoformat(cycle_at).timestamp() >= panel['created_at'] and
                      panel['rss_mb'] < guard['limit_mb']):
                    recovery.update(status='CONFIRMED', confirmed_at=now.isoformat(), panel_pid=panel['pid'])
                result['recovery'] = recovery
                confirmed = recovery['status'] == 'CONFIRMED'
                add('Recuperação após reinício', 'OK' if confirmed else 'PENDING',
                    'Última tentativa teve retomada confirmada: novo painel, resposta e ciclo posterior, memória abaixo do limite.' if confirmed else
                    'Tentativa registrada; aguardando novo painel, resposta, ciclo posterior e memória abaixo do limite. Não confirmada como recuperada.')
    if 'recovery' not in result:
        add('Recuperação após reinício', 'PENDING' if not guard_ok else 'OK',
            'Nenhuma nova tentativa registrada nesta proteção; não foi provocado reinício de teste.')
    return result


def observe(root, *, cycle_at, server_ok, previous=None):
    try:
        panels, guards = processes(root)
        heartbeat = read_json(root/'.traderia/runtime/streamlit_ram_guard_state.json')
        return evaluate(panels, guards, heartbeat, cycle_at=cycle_at, server_ok=server_ok, previous=previous)
    except Exception as exc:
        return dict(checks=[dict(name='Memória e proteção do painel', status='PENDING',
            explanation='Leitura independente incompleta: '+type(exc).__name__)])
