import pdfplumber
import os
import glob

antm_dir = r'C:\Users\Salen Nhean\Downloads\antm\antm'

# Find all PDF directories
pdf_dirs = [
    'product_catalogs/pdf',
    'store_reports/pdf',
    'annual_reports/pdf',
    'sales_receipts/pdf',
    'promotional_flyers/pdf',
    'purchase_orders/pdf',
    'quarterly_reports/pdf',
    'shipping_manifests/pdf',
    'inventory_receiving/pdf',
    'warehouse_picking_slips/pdf'
]

print("="*80)
print("Exploring PDF Files")
print("="*80)

total_pdfs = 0
total_pages = 0

for pdf_dir in pdf_dirs:
    dir_path = os.path.join(antm_dir, pdf_dir)

    if not os.path.exists(dir_path):
        continue

    pdf_files = glob.glob(os.path.join(dir_path, '*.pdf'))

    if not pdf_files:
        continue

    print(f"\n{pdf_dir}:")
    print(f"  Files: {len(pdf_files)}")

    # Sample first PDF
    if pdf_files:
        sample_pdf = pdf_files[0]
        try:
            with pdfplumber.open(sample_pdf) as pdf:
                num_pages = len(pdf.pages)
                total_pages += num_pages

                print(f"  Sample: {os.path.basename(sample_pdf)}")
                print(f"  Pages: {num_pages}")

                # Extract text from first page
                if num_pages > 0:
                    page = pdf.pages[0]
                    text = page.extract_text()

                    if text:
                        print(f"  First page preview:")
                        lines = text.split('\n')[:10]
                        for line in lines:
                            print(f"    {line[:80]}")

                    # Check for tables
                    tables = page.extract_tables()
                    if tables:
                        print(f"  Tables found on page 1: {len(tables)}")
        except Exception as e:
            print(f"  Error reading PDF: {e}")

    total_pdfs += len(pdf_files)

print(f"\n{'='*80}")
print(f"Total PDFs: {total_pdfs}")
print(f"Estimated total pages: {total_pages * total_pdfs // len([d for d in pdf_dirs if os.path.exists(os.path.join(antm_dir, d))])}")
print(f"{'='*80}")
