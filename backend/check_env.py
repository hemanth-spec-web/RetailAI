import sys

for pkg in ['cv2', 'ultralytics', 'torch', 'numpy']:
    try:
        mod = __import__(pkg)
        ver = getattr(mod, '__version__', 'installed')
        print(f"{pkg}: {ver}")
    except Exception as e:
        print(f"{pkg}: NOT INSTALLED ({e})")
