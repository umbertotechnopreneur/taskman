"""Console entry point for the self-contained release bundle."""

import asyncio
from multiprocessing import freeze_support
import sys

from cputaskman.cli import main


async def verify_bundle() -> None:
    from textual.widgets import DataTable

    from cputaskman.app import CpuTaskManager
    from cputaskman.models import Process, Sample

    class SyntheticCollector:
        def sample(self) -> Sample:
            row = Process(42, 1.0, 'synthetic', 12.5, 5.0, 8_388_608, 1, 'running')
            return Sample(12.5, 8, 1.0, (row,))

    app = CpuTaskManager(collector=SyntheticCollector(), interval=60)
    async with app.run_test(size=(80, 24)) as pilot:
        await app.workers.wait_for_complete()
        await pilot.pause()
        if app.query_one(DataTable).row_count != 1:
            raise RuntimeError('The bundled interface did not render the synthetic process')


if __name__ == '__main__':
    freeze_support()
    if sys.argv[1:] == ['--verify-bundle']:
        asyncio.run(verify_bundle())
    else:
        raise SystemExit(main())
