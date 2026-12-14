# Salin isi berkas ini ke WSGI configuration file di tab Web PythonAnywhere.
# Ganti NAMA_USER dengan username PythonAnywhere-mu dan isi token panitia.
# Token hanya ditulis di berkas WSGI di PythonAnywhere, jangan di-commit ke GitHub
# dengan nilai asli.
import os
import sys

PROJECT = "/home/NAMA_USER/survei_keuangan_surveyor"
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

os.environ["DASHBOARD_TOKEN"] = "GANTI-DENGAN-TOKEN-PANITIA"
os.environ["DATA_FILE"] = "/home/NAMA_USER/hasil_rekap.json"

from app import app as application  # noqa: E402
