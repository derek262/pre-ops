"""OCR every file in <pdf_dir> into <txt_dir>/<id>.txt (cached; skips files already done).
PDF: embedded text via pdftotext when it has real text, else tesseract at 300 dpi (all pages, up to 40).
Images: tesseract. XLSX: cell text. Usage: python3 ocr_docs.py <pdf_dir> <txt_dir> [workers]"""
import os, sys, subprocess, tempfile, glob
from concurrent.futures import ProcessPoolExecutor

def tess(img):
    return subprocess.run(['tesseract', img, '-', '--psm', '6'], capture_output=True, text=True).stdout

def ocr(path):
    ext = path.rsplit('.', 1)[-1].lower()
    if ext == 'pdf':
        txt = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True).stdout
        if len(''.join(txt.split())) >= 200:
            return 'TEXT', txt
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['pdftoppm', '-r', '300', '-gray', '-png', '-l', '40', path, d + '/p'], capture_output=True)
            pages = sorted(glob.glob(d + '/p*.png'))
            return 'OCR', '\n\f\n'.join(tess(p) for p in pages)
    if ext in ('jpg', 'jpeg', 'png', 'jfif', 'tif', 'tiff'):
        return 'OCR', tess(path)
    if ext == 'xlsx':
        import openpyxl
        wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
        return 'XLSX', '\n'.join('  '.join(str(c) for c in row if c is not None)
                                for ws in wb.worksheets for row in ws.iter_rows(values_only=True))
    return 'SKIP', ''

def job(args):
    src, dst = args
    try:
        how, txt = ocr(src)
    except Exception as e:
        how, txt = 'ERROR', str(e)
    open(dst, 'w').write(how + '\n' + txt)
    return os.path.basename(src), how, len(txt)

if __name__ == '__main__':
    src_dir, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    todo = []
    for f in sorted(os.listdir(src_dir)):
        dst = os.path.join(out_dir, f.rsplit('.', 1)[0] + '.txt')
        if not os.path.exists(dst):
            todo.append((os.path.join(src_dir, f), dst))
    with ProcessPoolExecutor(int(sys.argv[3]) if len(sys.argv) > 3 else os.cpu_count()) as ex:
        for r in ex.map(job, todo):
            print(*r, sep='\t', flush=True)
