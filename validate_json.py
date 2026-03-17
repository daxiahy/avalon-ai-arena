import json
import os

def validate_json_file(file_path):
    """
    验证单个JSON文件
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f'✓ {file_path}: JSON syntax is valid')
        if isinstance(data, dict):
            print(f'  - {len(data)} top-level keys')
        elif isinstance(data, list):
            print(f'  - {len(data)} items')
        return True
    except json.JSONDecodeError as e:
        print(f'✗ {file_path}: JSON syntax error: {e}')
        return False
    except Exception as e:
        print(f'✗ {file_path}: Error: {e}')
        return False

def validate_schema_directory(directory):
    """
    验证目录下的所有JSON文件
    """
    print(f'\n验证目录: {directory}')
    print('-' * 60)
    
    valid_count = 0
    invalid_count = 0
    
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.json'):
                file_path = os.path.join(root, file)
                if validate_json_file(file_path):
                    valid_count += 1
                else:
                    invalid_count += 1
    
    print('-' * 60)
    print(f'验证完成: {valid_count} 个有效文件, {invalid_count} 个无效文件')
    return invalid_count == 0

if __name__ == "__main__":
    schema_dir = 'prompt/schema'
    if os.path.exists(schema_dir):
        validate_schema_directory(schema_dir)
    else:
        print(f'目录不存在: {schema_dir}')
