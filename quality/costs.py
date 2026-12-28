"""What one video costs, as an estimate from its script (prices in config.yaml)."""

from . import config


def estimate(s):
    c = config.settings()['costs']
    spoken = sum(map(len, s['lines'])) + c['fixed_characters']
    made = sum(
        1
        for v in s['sounds'].values()
        for w in (v[1::2] if isinstance(v, list) else [v])
        if not w.startswith(('LIB ', 'SCARE '))
    )
    a = config.settings()['audio']
    credits = round(
        spoken * c['credits_per_character']
        + made * c['credits_per_sound']
        + a['music_seconds'] / 60 * c['credits_per_music_minute']
        + a['pronunciation']['listen_seconds'] / 60 * c['credits_per_minute_heard']
    )
    return dict(
        elevenlabs_credits=credits,
        pictures=len(s['scenes']) + 1,
        dollars=round(credits / 1000 * c['dollars_per_1000_credits'], 2),
    )


def month(reg, day):
    """credits of the stories first seen in the month of this day"""
    return sum(
        (r.get('cost') or {}).get('elevenlabs_credits', 0)
        for r in reg.values()
        if r.get('first_seen', '')[:7] == day[:7]
    )
