"""week02-rag/rag.py와 같은 일을 LangChain으로: 제목 단위 자르기 → bge-m3 → 가까운 조각 2개 → 붙여서 묻기."""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_text_splitters import MarkdownHeaderTextSplitter

PROMPT = ChatPromptTemplate.from_template("아래 규정만 보고 한 문장으로 답해. 규정에 없으면 '모름'.\n\n{context}\n\n질문: {question}")


def build(doc, model="gemma4:e4b", k=2):
    parts = MarkdownHeaderTextSplitter([("#", "h1")], strip_headers=False).split_text(doc)
    store = InMemoryVectorStore.from_documents(parts, OllamaEmbeddings(model="bge-m3"))
    retriever, chain = store.as_retriever(search_kwargs={"k": k}), PROMPT | ChatOllama(model=model)

    def ask(question):
        ctx = "\n---\n".join(d.page_content for d in retriever.invoke(question))
        return chain.invoke({"context": ctx, "question": question}).content.strip()

    return ask
