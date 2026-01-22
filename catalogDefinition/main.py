import csv
from google.cloud import bigquery
from read_csv import read_tables, wanted_tables, read_def, definitions, conflicts, warnings_dict
from write_csv import write_def
from config import project_id, datasets_to_search, tables_file, definitions_file, output_file



def main():
    client = bigquery.Client(project=project_id)

    # 1. Load requested tables (case-insensitive)
    read_tables(tables_file)
    print(f"Looking for {len(wanted_tables)} tables across {len(datasets_to_search)} datasets...\n")

    # 2. Load definitions + detect conflicts
    read_def(definitions, conflicts, warnings_dict, definitions_file)

    # Add warnings for conflicts
    # Mark conflicting columns
    for key, defs in conflicts.items():
        defs = conflicts[key]
        definitions[key] = f" {' | '.join(set(defs))}"
        warnings_dict[key].append(f"CONFLICT! Multiple definitions")
    

    # 3. Track which tables were found
    found_tables = set()
    output_rows = []

    for dataset_id in datasets_to_search:
        print(f"Scanning dataset: {dataset_id}")
        try:
            tables = client.list_tables(dataset_id)
            for table in tables:
                table_id = table.table_id
                if table_id.lower() not in wanted_tables:
                    continue

                found_tables.add(table_id.lower())
                print(f"  Found & processing: entrance {dataset_id}.{table_id}")

                full_table = f"{project_id}.{dataset_id}.{table_id}"
                try:
                    bq_table = client.get_table(full_table)
                    for field in bq_table.schema:
                        col = field.name
                        col_key = col.lower()   # normalized lookup key
                        heb = definitions.get(col_key, '')
                        warning = "; ".join(warnings_dict.get(col_key, []))

                        # OUTPUT keeps original column name
                        output_rows.append([dataset_id, table_id, col, heb, warning])



                except Exception as e:
                    warning = "; ".join(warnings_dict.get(col, [])) or str(e)
                    output_rows.append([dataset_id, table_id, col, definitions.get(col, ''), warning])


        except Exception as e:
            print(f"  Cannot access dataset {dataset_id}: {e}")

    # 4. Add warnings for missing tables
    missing_tables = wanted_tables - found_tables
    for missing in missing_tables:
        orig_name = next((t for t in wanted_tables if t.lower() == missing), missing)
        warning = "TABLE NOT FOUND in any of the specified datasets"
        print(f"  NOT FOUND: {orig_name}")
        output_rows.append(['WARNING', orig_name, 'WARNING', '', warning])

    # 5. Write final CSV (no header, UTF-8, Hebrew safe)
    write_def(output_file, output_rows)

    # Summary
    print("\n" + "="*60)
    print(f"Finished!")
    print(f"  Tables requested   : {len(wanted_tables)}")
    print(f"  Tables found       : {len(found_tables)}")
    print(f"  Tables missing     : {len(missing_tables)}")
    if conflicts:
        print(f"  Conflicting columns: {len(conflicts)} ← check output!")
    print(f"  Total rows written : {len(output_rows)} → {output_file}")
    print("="*60)

if __name__ == "__main__":
    main()
