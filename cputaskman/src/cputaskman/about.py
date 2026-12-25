"""Product information for the terminal dialog and plain-text --about."""
from . import __version__

IDENTITY = f'CPU TaskMan {__version__}'
AUTHOR = 'Umberto Giacobbi'
TECHNOLOGY = 'Python · Textual · psutil  |  MIT'
PURPOSE = 'Ho creato questo monitor per capire quali processi usano la CPU su Windows e Linux.'
CREDIT = 'Interfaccia derivata da RAM TaskMan e da\nGPU Taskman · Scott Hanselman (MIT)'
LINKS = {
    'manifesto': 'https://umbertogiacobbi.biz/vibeware/manifesto',
    'source': 'https://github.com/umbertotechnopreneur/taskman/tree/main/cputaskman',
    'website': 'https://umbertogiacobbi.biz',
}


def plain_text() -> str:
    return '\n'.join((
        IDENTITY, PURPOSE, AUTHOR, LINKS['website'],
        'VibeWare · ' + LINKS['manifesto'], LINKS['source'], TECHNOLOGY,
        CREDIT,
    ))
