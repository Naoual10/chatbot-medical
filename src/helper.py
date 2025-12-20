# src/helper.py → VERSION 100 % FONCTIONNELLE (décembre 2025)

from typing import List
from langchain_community.document_loaders import PyPDFLoader, DirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter      # ← bon import 2025
from langchain_huggingface import HuggingFaceEmbeddings                  # ← bon import 2025
from langchain_core.documents import Document                            # ← bon import 2025


# Charger tous les PDF du dossier
def load_pdf_file(data_path: str) -> List[Document]:
    loader = DirectoryLoader(
        data_path,
        glob="**/*.pdf",           # ** pour récursif (sous-dossiers aussi)
        loader_cls=PyPDFLoader,
        show_progress=True
    )
    documents = loader.load()
    print(f"{len(documents)} pages chargées depuis les PDF")
    return documents


# Filtre minimal : garde seulement le texte + la source (utile pour Pinecone)
def filter_to_minimal_docs(docs: List[Document]) -> List[Document]:
    minimal_docs = []
    for doc in docs:
        source = doc.metadata.get("source", "unknown")
        minimal_docs.append(
            Document(
                page_content=doc.page_content,
                metadata={"source": source}
            )
        )
    return minimal_docs


# Découper en chunks
def text_split(extracted_data: List[Document]) -> List[Document]:
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,           # un peu plus que 20 → meilleur contexte
        length_function=len,
        add_start_index=True
    )
    text_chunks = text_splitter.split_documents(extracted_data)
    print(f"{len(text_chunks)} chunks créés")
    return text_chunks


# Télécharger les embeddings HuggingFace (léger et rapide)
def download_hugging_face_embeddings() -> HuggingFaceEmbeddings:
    print("Téléchargement du modèle d'embeddings all-MiniLM-L6-v2 (384 dim)...")
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={'device': 'cpu'},        # force CPU (parfait pour ton PC 8 Go RAM)
        encode_kwargs={'normalize_embeddings': True}
    )
    print("Embeddings prêts !")
    return embeddings