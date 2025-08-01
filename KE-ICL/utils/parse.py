import argparse

def parse_args():
    parser = argparse.ArgumentParser(description="Argument parser for the augmentation tool")

    parser.add_argument('--db_name', type=str, required=True,
                        help='Name of the database.')
    parser.add_argument('--schema_path', type=str, required=True,
                        help='Path to the database schema JSON file.')
    parser.add_argument('--db_path', type=str, required=True,
                        help='Path to the SQLite database file.')
    parser.add_argument('--root_path', type=str, required=True,
                        help='Root path for data and output.')
    parser.add_argument('--history_query_path', type=str, required=True,
                        help='Path to the historical query file.')
    parser.add_argument('--history_sample_num', type=int, default=800,
                        help='Number of historical queries to sample.')
    parser.add_argument('--aug_sql_max_num', type=int, default=3000,
                        help='Number of augmented questions to generate (default: 1).')
    parser.add_argument('--aug_col_num', type=int, default=1,
                        help='Number of columns to augment (default: 1).')
    parser.add_argument('--aug_value_num', type=int, default=1,
                        help='Number of values to augment (default: 1).')
    parser.add_argument('--aug_question_max_num', type=int, default=3000,
                        help='Number of augmented questions to generate (default: 1).')
    parser.add_argument('--aug_style_num', type=int, default=2,
                        help='Number of question styles to generate (default: 1).')
    parser.add_argument('--mode', type=str, default='all', choices=['all','kg'],
                        help='The mode to run the script in (default: all).')


    args = parser.parse_args()
    return args

if __name__ == '__main__':
    args = parse_args()
    print("Parsed arguments:")
    for arg, value in vars(args).items():
        print(f"{arg}: {value}")