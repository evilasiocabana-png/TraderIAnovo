"""Offline-only replay of the production filter against an exported MT5 file.

No MetaTrader import. Attribution preserves recorded exits; it is NOT a strategy
backtest, and does not recompute baskets, channels, pairing, prices or costs.
"""
import argparse
import csv
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from application.real_gold_volatility import ChannelPause, VERSION


def replay(bars, cutoff):
    model = ChannelPause()
    events = []
    spans = []
    start = None
    for row in bars:
        if row['time'] + 300 > cutoff:
            break
        event = model.advance(row)
        if event:
            at = row['time'] + 300
            events.append(dict(event=event, broker_time=at, atr=model.atr,
                               frozen_atr=model.anchor, sma_touched=model.touched))
            if event == 'PAUSE':
                start = at
            else:
                spans.append((start, at))
                start = None
    if start is not None:
        spans.append((start, None))
    return model, events, spans


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path, required=True)
    parser.add_argument('--operations', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    snapshot = json.loads(args.snapshot.read_text(encoding='utf-8-sig'))
    bars = snapshot['rates']['M5']
    cutoff = snapshot['ticks']['XAUUSD']['time']
    model, events, spans = replay(bars, cutoff)
    result = dict(version=VERSION, observed_at=snapshot.get('observed_at'),
                  source_sha256=hashlib.sha256(args.snapshot.read_bytes()).hexdigest(),
                  events=events, state=asdict(model),
                  limitation='Atribuicao de operacoes existentes, nao simulacao integral da estrategia. '
                  'Desligado preserva todas as operacoes; nenhum envio ou conexao MT5.')
    if args.operations:
        operations = list(csv.DictReader(args.operations.open(encoding='utf-8-sig')))
        removed = [t for t in operations if any(start <= float(t['setup']) and
                   (end is None or float(t['setup']) <= end) for start, end in spans)]
        actual = sum(float(t['net']) for t in operations)
        lost = sum(float(t['net']) for t in removed)
        result['attribution'] = dict(operations=len(operations), actual=round(actual, 2),
                                    retained=round(actual-lost, 2), removed=len(removed),
                                    removed_net=round(lost, 2),
                                    removed_winners=sum(float(t['net']) > 0 for t in removed))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k not in ('events', 'state')}))


if __name__ == '__main__':
    main()
