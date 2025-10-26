import json
import random

def clean_text(text):
    """More careful text cleaning"""
    text = text.strip()
    text = ' '.join(text.split())  # Remove extra whitespace
    return text

with open('data.json') as f:
    data = json.load(f)

augmented = []
for conv in data['conversation']:
    # Clean all fields first
    conv = {k: clean_text(v) for k, v in conv.items()}
    
    # Skip empty conversations
    if not all(conv.values()):
        continue
        
    # Original
    augmented.append(conv)
    
    # Simple variations (only if makes sense)
    if '?' in conv['english']:
        new_conv = {
            'english': conv['english'].replace('?', ' please tell me?'),
            'original': conv['original'].replace('?', ' thiyono?'),
            'response_original': conv['response_original'],
            'response_english': conv['response_english']
        }
        augmented.append(new_conv)

# Save with better formatting
with open('augmented_data.json', 'w') as f:
    json.dump({'conversation': augmented}, f, indent=2, ensure_ascii=False)