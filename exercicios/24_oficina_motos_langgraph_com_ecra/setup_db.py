import os
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.sql import func
import chromadb

Base = declarative_base()

class Cliente(Base):
    __tablename__ = 'clientes'
    id = Column(Integer, primary_key=True)
    nome = Column(String, nullable=False)
    telefone = Column(String, nullable=False)
    modelo_moto = Column(String, nullable=False)
    placa = Column(String, nullable=False, unique=True)

class Servico(Base):
    __tablename__ = 'servicos'
    id = Column(Integer, primary_key=True)
    cliente_id = Column(Integer, ForeignKey('clientes.id'))
    descricao = Column(String, nullable=False)
    data_agendamento = Column(String, nullable=False)
    status = Column(String, default="agendado") # agendado, em_orcamento, aprovado, concluido

class Orcamento(Base):
    __tablename__ = 'orcamentos'
    id = Column(Integer, primary_key=True)
    servico_id = Column(Integer, ForeignKey('servicos.id'))
    valor_pecas = Column(Float, nullable=False)
    valor_mao_obra = Column(Float, nullable=False)
    total = Column(Float, nullable=False)
    aprovado = Column(Boolean, default=False)

class Cobranca(Base):
    __tablename__ = 'cobrancas'
    id = Column(Integer, primary_key=True)
    servico_id = Column(Integer, ForeignKey('servicos.id'))
    valor = Column(Float, nullable=False)
    status_pagamento = Column(String, default="pendente") # pendente, pago

def setup_postgres():
    print("Conectando ao PostgreSQL...")
    engine = create_engine('postgresql://oficina_user:oficina_password@db:5432/oficina_motos')
    
    # Retry mechanism to wait for the database
    import time
    from sqlalchemy.exc import OperationalError
    max_retries = 10
    for i in range(max_retries):
        try:
            print(f"Tentativa de conexão com o banco ({i+1}/{max_retries})...")
            # Tenta conectar
            conn = engine.connect()
            conn.close()
            break
        except OperationalError:
            print("Banco de dados não está pronto ainda. Aguardando 3 segundos...")
            time.sleep(3)
    else:
        print("Erro: Não foi possível conectar ao banco de dados após várias tentativas.")
        return

    print("Criando tabelas...")
    Base.metadata.create_all(engine)
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Verifica se já tem clientes
    if session.query(Cliente).count() == 0:
        print("Inserindo 10 clientes iniciais...")
        clientes_iniciais = [
            Cliente(nome="João Silva", telefone="11999991111", modelo_moto="Honda CG 160", placa="ABC1234"),
            Cliente(nome="Maria Oliveira", telefone="11999992222", modelo_moto="Yamaha Fazer 250", placa="DEF5678"),
            Cliente(nome="Carlos Souza", telefone="11999993333", modelo_moto="Honda CB 500F", placa="GHI9012"),
            Cliente(nome="Ana Pereira", telefone="11999994444", modelo_moto="Kawasaki Ninja 400", placa="JKL3456"),
            Cliente(nome="Pedro Santos", telefone="11999995555", modelo_moto="BMW G310 GS", placa="MNO7890"),
            Cliente(nome="Lucas Lima", telefone="11999996666", modelo_moto="Triumph Tiger 900", placa="PQR1234"),
            Cliente(nome="Juliana Costa", telefone="11999997777", modelo_moto="Suzuki V-Strom 650", placa="STU5678"),
            Cliente(nome="Marcos Almeida", telefone="11999998888", modelo_moto="Honda PCX 150", placa="VWX9012"),
            Cliente(nome="Fernanda Rocha", telefone="11999999999", modelo_moto="Yamaha NMAX 160", placa="YZA3456"),
            Cliente(nome="Rafael Mendes", telefone="11999990000", modelo_moto="Royal Enfield Meteor 350", placa="BCD7890")
        ]
        session.add_all(clientes_iniciais)
        session.commit()
        print("Clientes inseridos com sucesso!")
    else:
        print("Clientes já existem no banco de dados.")

def setup_chromadb():
    print("Configurando ChromaDB local...")
    db_path = os.path.join(os.path.dirname(__file__), "chroma_db")
    client = chromadb.PersistentClient(path=db_path)
    
    collection_name = "faq_oficina"
    # Tentar apagar se já existe para recriar
    try:
        client.delete_collection(collection_name)
    except:
        pass
        
    collection = client.create_collection(collection_name)
    
    documentos = [
        "A oficina funciona de segunda a sexta, das 08:00 às 18:00, e aos sábados das 08:00 às 12:00.",
        "Oferecemos serviços de troca de óleo, revisão geral, troca de pneus, alinhamento, balanceamento, limpeza de bico e reparos no motor.",
        "A troca de óleo padrão custa em média R$ 50,00, dependendo do modelo da moto.",
        "Uma revisão geral básica tem o valor inicial de R$ 150,00.",
        "A troca de pneus varia de R$ 200,00 a R$ 800,00 dependendo da marca e do modelo da moto.",
        "Todos os nossos serviços têm garantia de 90 dias conforme o código de defesa do consumidor.",
        "Aceitamos pagamentos via PIX, Cartão de Crédito em até 3x sem juros e Dinheiro.",
        "O orçamento é gratuito se o serviço for realizado na nossa oficina. Caso o cliente desista após o diagnóstico, é cobrada uma taxa de R$ 50,00."
    ]
    ids = [f"faq_{i}" for i in range(len(documentos))]
    
    collection.add(
        documents=documentos,
        ids=ids
    )
    print(f"Inseridos {len(documentos)} documentos no ChromaDB em {db_path}.")

if __name__ == "__main__":
    setup_postgres()
    setup_chromadb()
    print("Setup finalizado com sucesso!")
