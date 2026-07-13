$ErrorActionPreference = "Stop"

python -c "import importlib.util as u; mods=['PIL','moviepy','cv2','numpy','matplotlib','imageio']; print('\n'.join(f'{m}={bool(u.find_spec(m))}' for m in mods))"

