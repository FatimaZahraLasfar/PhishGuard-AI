# Data: how to obtain it

Nothing has been downloaded yet. No file in this repository contains dataset statistics measured by us.

1. **Phish360** (main dataset). Open https://web.cs.hacettepe.edu.tr/~selman/phish360-dataset/ , press
   "Download Now!" and fill in the Google Form. Send it early: we do not know how long approval takes.
   Extract into `data/raw/phish360/{trainval,test}/`.
2. **PhiUSIIL**. https://archive.ics.uci.edu/dataset/967 -> place the CSV in `data/raw/phiusiil/`.
3. **Phish-IRIS** (optional, external test). https://web.cs.hacettepe.edu.tr/~selman/phish-iris-dataset/
   -> `data/raw/phish-iris/{train,val}/<class>/`.

Then, from the repository root:

    python scripts/verify_datasets.py

Do not commit or redistribute raw data. Never open phishing URLs or HTML files in a browser.
