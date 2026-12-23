"""Free Telugu voice for TEST videos only (env TEST_VOICE=1): no account, no key, no ElevenLabs credits.

Meta's open MMS Telugu model (facebook/mms-tts-tel, licence CC BY-NC 4.0: fine for a private test, not for a published
or monetised video), or espeak-ng if the model can't be loaded. Both read Telugu script only, so write English words in Telugu.
"""
import subprocess, sys
import numpy as np

_M = {}


def _load():
    if 'm' in _M: return
    try:
        import torch
        from transformers import AutoTokenizer, VitsModel
        _M['torch'] = torch
        _M['t'] = AutoTokenizer.from_pretrained('facebook/mms-tts-tel'); _M['m'] = VitsModel.from_pretrained('facebook/mms-tts-tel')
        print('test voice: MMS Telugu (free)', flush=True)
    except Exception as e:
        _M['m'] = None; print(f'test voice: espeak-ng (free; MMS not available: {type(e).__name__})', flush=True)


def speak(text, decode):
    """-> float mono audio at voice_te.py's sample rate; decode = its ffmpeg decoder"""
    _load()
    if _M['m'] is not None:
        torch = _M['torch']; torch.manual_seed(7)
        ids = _M['t'](text, return_tensors='pt')
        if ids['input_ids'].shape[-1] > 3:
            with torch.no_grad(): x = _M['m'](**ids).waveform[0].numpy()
            import io
            from scipy.io import wavfile
            b = io.BytesIO(); wavfile.write(b, _M['m'].config.sampling_rate, (np.clip(x, -1, 1) * 32767).astype(np.int16))
            return decode(b.getvalue())
    r = subprocess.run(['espeak-ng', '-v', 'te', '-s', '150', '--stdout', text], capture_output=True)
    if r.returncode or len(r.stdout) < 100: sys.exit(f'free test voice failed: {r.stderr.decode()[:200]}')
    return decode(r.stdout)
