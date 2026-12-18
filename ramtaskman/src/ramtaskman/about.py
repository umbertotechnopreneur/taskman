"""Product information for the terminal dialog and plain-text --about."""
from . import __version__
from .i18n import translate

IDENTITY = f'RAM TaskMan {__version__}'
AUTHOR = 'Umberto Giacobbi'
TECHNOLOGY = 'Python · Textual · psutil  |  MIT'
LINKS = {
    'manifesto': 'https://umbertogiacobbi.biz/vibeware/manifesto',
    'source': 'https://github.com/umbertotechnopreneur/taskman',
    'website': 'https://umbertogiacobbi.biz',
}


def plain_text(language: str) -> str:
    return '\n'.join((
        IDENTITY, translate(language, 'about_purpose'), AUTHOR, LINKS['website'],
        'VibeWare · ' + LINKS['manifesto'], LINKS['source'], TECHNOLOGY,
        translate(language, 'about_provenance'),
    ))
