import json
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

os.environ["TOKENIZERS_PARALLELISM"] = "true"


from utils.format_normalize import format_qa, llamafactory_sft_format,convert_floats
from utils.content_match import match_db_content
from utils.relevant_kg_search import add_relevant_kg
from utils.schema_linking import db_schema_linking
from utils.parse import parse_args


def main(args):

    save_folder_path = args.output_folder
    if not os.path.exists(save_folder_path):
        os.makedirs(save_folder_path)
    kg_list_path = os.path.join(save_folder_path, "add_kg_list.json")
    schema_list_path = os.path.join(save_folder_path, "add_schema_list.json")

    #### print args
    print("MAX_KG_NUM", args.max_kg_num)
    print("NEED QA", args.use_qa)
    print("NEED SCHEMA", args.use_enhanced_schema)
    print("NEED DK", args.use_domain)
    normalized_qa_list, db_ids = format_qa(args.qa_path)
    ####noramlzier qa_list
    if not os.path.exists(kg_list_path):
        print("No kg_list, Start to add kg")

        print("Contain db", db_ids)
        add_kg_list = add_relevant_kg( normalized_qa_list, db_ids, args.data_root_path)
        print("Finish adding relevant")

        ####mactch content
        # normalized_qa_list = normalized_qa_list[:min(len(normalized_qa_list),100)]
        add_content_list = match_db_content( add_kg_list, db_ids, args.schema_path,
                                        args.db_content_index_path, args.use_evidence)
        print("Finish matching. Start adding relevant knowledge")
        add_content_list =  convert_floats(add_content_list)
        with open(kg_list_path, "w") as f:
            json.dump(add_content_list, f, indent=4)
        ##relevant knowledge list

    else:
        with open(kg_list_path, 'r') as f:
            add_content_list = json.load(f)
            ####mactch content
        # normalized_qa_list = normalized_qa_list[:min(len(normalized_qa_list),100)]
        # add_content_list = match_db_content(add_kg_list, db_ids, args.schema_path,
        #                                     args.db_content_index_path, args.use_evidence)
        print("Finish matching. Start adding relevant knowledge")

    if not os.path.exists(schema_list_path):
        print("No schema_list, Start to schema linking")
        ###schema linking
        add_schema_list = db_schema_linking(add_content_list, args.data_root_path ,args.schema_path,args.sic_path,args.tokenize_path,
                                            args.use_kg,args.use_evidence, args.use_enhanced_schema ,args.mode,args.selected_table_num,
                                            args.selected_col_num)
        with open(schema_list_path, "w") as f:
            json.dump(add_schema_list, f, indent=4)
    else:
        with open(schema_list_path, 'r') as f:
            add_schema_list = json.load(f)
    print("Finish max kg num")
    sft_format_list = llamafactory_sft_format(add_schema_list, args.max_kg_num,  args.use_content,args.use_qa, args.use_domain, args.use_evidence, args.kg_ranked)
    with open(os.path.join(save_folder_path, "sft_format_list.json"), 'w') as f:
        json.dump(sft_format_list, f, indent=4)

    print("Save to {}".format(save_folder_path))

if __name__ == '__main__':
    args = parse_args()
    main(args)
