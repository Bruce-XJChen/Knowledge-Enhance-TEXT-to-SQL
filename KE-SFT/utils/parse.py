import argparse

def parse_args():
    parser = argparse.ArgumentParser(description="Argument parser for the augmentation tool")
    parser.add_argument('--qa_path', type=str, required=True,
                        help='Path to the input QA JSON file.')
    parser.add_argument('--db_content_index_path', type=str, required=True,
                        help='Path to the database content index.')
    parser.add_argument('--output_folder', type=str, required=True,
                        help='Path to the output folder for processed data.')
    parser.add_argument('--schema_path', type=str, required=True,
                        help='Path to the database schema JSON file.')
    parser.add_argument('--data_root_path', type=str, required=True,
                        help='Root path for data and output.')

    parser.add_argument('--sic_path', type=str, required=True,
                        help='Path to the schema item classifier model.')
    parser.add_argument('--tokenize_path', type=str, required=True,
                        help='Path to the tokenizer model.')

    parser.add_argument('--use_qa', action='store_true',
                        help='Whether to use knowledge graph information.')
    parser.add_argument('--use_domain', action='store_true',
                        help='Whether to use knowledge graph information.')
    parser.add_argument('--use_evidence', action='store_true',
                        help='Whether to use evidence information.')
    parser.add_argument('--use_content', action='store_true',
                        help='Whether to use content information.')
    parser.add_argument('--use_kg', action='store_true',
                        help='Whether to use kg information.')
    parser.add_argument('--use_enhanced_schema', action='store_true',
                        help='Whether to use enhacned schema information.')
    parser.add_argument('--kg_ranked',  action='store_true',
                        help='Whether to use enhacned schema information.')

    parser.add_argument('--selected_table_num', type=int, default=5,
                        help='Number of selected tables for schema linking (default: 5).')
    parser.add_argument('--selected_col_num', type=int, default=12,
                        help='Number of selected columns for schema linking (default: 12).')
    parser.add_argument('--max_kg_num', type=int, default=10)

    parser.add_argument('--mode', type=str, default='all', choices=['train','eval'],
                        help='build train or dev dataset')


    args = parser.parse_args()
    return args

if __name__ == '__main__':
    args = parse_args()
    print("Parsed arguments:")
    for arg, value in vars(args).items():
        print(f"{arg}: {value}")