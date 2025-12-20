# store_index.py → VERSION FINALE QUI MARCHE À 100 %
from dotenv import load_dotenv
import os
from src.helper import (
    load_pdf_file, 
    filter_to_minimal_docs, 
    text_split, 
    download_hugging_face_embeddings
)
from pinecone import Pinecone, ServerlessSpec
from langchain_pinecone import PineconeVectorStore

load_dotenv()

# Clé Pinecone
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
if not PINECONE_API_KEY:
    raise ValueError("PINECONE_API_KEY manquante dans .env")

pc = Pinecone(api_key=PINECONE_API_KEY)

index_name = "medical-chatboot"

# Création de l'index s'il n'existe pas
if index_name not in pc.list_indexes().names():
    print(f"Création de l'index {index_name}...")
    pc.create_index(
        name=index_name,
        dimension=384,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1")
    )
    print("Index créé !")

# === CHARGEMENT + TRAITEMENT DES PDF ===
print("Chargement des PDF depuis le dossier 'data/'...")
extracted_data = load_pdf_file(data_path='data/')          # ← CORRIGÉ ICI
filtered_data = filter_to_minimal_docs(extracted_data)
text_chunks = text_split(filtered_data)

print(f"{len(text_chunks)} chunks prêts")

# === EMBEDDINGS ===
print("Chargement du modèle d'embeddings...")
embeddings = download_hugging_face_embeddings()

# === INSERTION DANS PINECONE ===
print("Insertion dans Pinecone (patiente 30s-2min)...")
PineconeVectorStore.from_documents(
    documents=text_chunks,
    embedding=embeddings,
    index_name=index_name
)

print("")
print("INDEX MÉDICAL CRÉÉ ET PRÊT !")
print(f"→ Index : {index_name}")
print(f"→ {len(text_chunks)} chunks indexés")
print("Tu peux maintenant lancer le chatbot")