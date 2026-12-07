from openpyxl import load_workbook


def load_juste_prix_matrix(excel_path):
    wb = load_workbook(
        excel_path,
        read_only=True,
        data_only=True,
    )

    ws = wb["Relevé"]
    rows = []
    current_block = ""

    for row_number, values in enumerate(
        ws.iter_rows(
            min_row=11,
            values_only=True,
        ),
        start=11,
    ):
        block = str(values[0] or "").strip()
        title = str(values[1] or "").strip()

        if block:
            current_block = block

        if not title:
            continue

        rows.append({
            "matrix_id": row_number,
            "sequence_index": len(rows),
            "block": current_block,
            "title": title,
            "reference_duration": str(
                values[4] or ""
            ),
            "genre_sacem": str(
                values[3] or ""
            ),
            "auteur": str(values[8] or ""),
            "compositeur": str(
                values[10] or ""
            ),
            "source": "MATRICE",
            "timing_source": "REFERENCE",
            "statut_validation": "pending",
        })

    wb.close()
    return rows