import nltk
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from collections import Counter
import string

# Download required NLTK resources
nltk.download('punkt')
nltk.download('stopwords')
nltk.download('averaged_perceptron_tagger')

def preprocess_text(text):
    # Tokenize the text
    tokens = word_tokenize(text)
    
    # Remove special characters and punctuation
    tokens = [word for word in tokens if word.isalnum()]
    
    # Remove stopwords
    stop_words = set(stopwords.words('english'))
    tokens = [word.lower() for word in tokens if word.lower() not in stop_words]
    
    # Perform Part of Speech (POS) tagging
    tagged_tokens = nltk.pos_tag(tokens)
    
    # Filter only nouns, adjectives, and verbs (keywords)
    keywords = [word for word, tag in tagged_tokens if tag.startswith(('N', 'J', 'V'))]
    
    return keywords

def count_keywords(keywords):
    return Counter(keywords)

# Sample text
test_text = "Natural Language Processing (NLP) is a fascinating field of artificial intelligence. It involves text processing, tokenization, and machine learning!"

# Process text
keywords = preprocess_text(test_text)
keyword_counts = count_keywords(keywords)

# Output results
print("Identified Keywords:", keywords)
print("Keyword Frequency:", keyword_counts)
