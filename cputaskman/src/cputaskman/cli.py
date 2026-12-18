"""Launch CPU taskman or emit a two-sample terminal/JSON report."""
import argparse
from dataclasses import asdict
import json
import math
import sys
from time import sleep

from . import __version__, about
from .collector import Collector
from .presentation import literal, memory, percent, ranked


def interval_seconds(value: str) -> float:
    try:
        seconds = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError('usa un intervallo numerico in secondi') from error
    if not math.isfinite(seconds) or not 0.2 <= seconds <= 60:
        raise argparse.ArgumentTypeError('usa un intervallo da 0.2 a 60 secondi')
    return seconds


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog='cputaskman', description='Monitora CPU e processi su Windows e Linux.')
    parser.add_argument('--version', action='version', version=__version__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--about', action='store_true', help='Informazioni su CPU TaskMan')
    mode.add_argument('--once', action='store_true', help='stampa un campione e termina')
    mode.add_argument('--json', action='store_true', help='stampa un campione JSON e termina')
    parser.add_argument('--interval', type=interval_seconds, default=1.0, metavar='SECONDI')
    args = parser.parse_args(argv)
    if args.about:
        print(about.plain_text())
        return 0
    if sys.platform != 'win32' and not sys.platform.startswith('linux'):
        parser.exit(1, 'CPU taskman supporta Windows e Linux.\n')

    collector = Collector()
    if args.once or args.json:
        collector.sample()
        sleep(args.interval)
        sample = collector.sample()
        if args.json:
            print(json.dumps(asdict(sample)))
        else:
            print(f'CPU {percent(sample.cpu)} · {len(sample.processes)} processi · {sample.sample_ms:.0f} ms')
            print('PID       CPU         RAM          Processo')
            for row in ranked(sample.processes, 'cpu')[:30]:
                print(f'{row.pid:<9} {percent(row.cpu):>6}  {memory(row.rss):>12}  {literal(row.name)}')
        return 0

    from .app import CpuTaskManager

    CpuTaskManager(collector, args.interval).run()
    return 0
