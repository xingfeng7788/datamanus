from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel
import os
import shutil
from sqlalchemy import text

from src.database import get_db
from src.models.user import User
from src.models.admin import DatabaseConfig
from src.api.dependencies import get_current_user
from src.api.auth import UserResponse
from src.service.auth import get_password_hash
from src.utils.graphiti_utils import get_graphiti_client

router = APIRouter(prefix="/api/admin", tags=["admin"])

# Dependency to check for admin
def get_admin_user(current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user does not have enough privileges"
        )
    return current_user

# --- User Management ---

class UserCreateRequest(BaseModel):
    username: str
    email: str
    password: str
    is_admin: bool = False
    is_active: bool = True

class UserUpdateRequest(BaseModel):
    username: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None
    is_admin: Optional[bool] = None
    is_active: Optional[bool] = None

@router.get("/users", response_model=List[UserResponse])
def get_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    users = db.query(User).offset(skip).limit(limit).all()
    return users

@router.post("/users", response_model=UserResponse)
def create_user(user: UserCreateRequest, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    db_user = db.query(User).filter(User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    db_email = db.query(User).filter(User.email == user.email).first()
    if db_email:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_password = get_password_hash(user.password)
    new_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        is_admin=user.is_admin,
        is_active=user.is_active
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(user_id: int, user_update: UserUpdateRequest, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user_update.username is not None:
         # Check if username exists if changed
         if user_update.username != db_user.username:
             if db.query(User).filter(User.username == user_update.username).first():
                 raise HTTPException(status_code=400, detail="Username already exists")
         db_user.username = user_update.username
         
    if user_update.email is not None:
         # Check if email exists if changed
         if user_update.email != db_user.email:
             if db.query(User).filter(User.email == user_update.email).first():
                 raise HTTPException(status_code=400, detail="Email already exists")
         db_user.email = user_update.email
         
    if user_update.password is not None:
        db_user.hashed_password = get_password_hash(user_update.password)
    
    if user_update.is_admin is not None:
        db_user.is_admin = user_update.is_admin
        
    if user_update.is_active is not None:
        db_user.is_active = user_update.is_active
        
    db.commit()
    db.refresh(db_user)
    return db_user

@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    db.delete(db_user)
    db.commit()
    return {"message": "User deleted"}

# --- Database Config Management ---

class DatabaseConfigCreate(BaseModel):
    name: str
    db_type: str
    host: str
    port: int
    username: str
    password: str
    database: str
    comment: Optional[str] = None

class DatabaseConfigResponse(DatabaseConfigCreate):
    id: int
    
    class Config:
        from_attributes = True

@router.get("/database-configs", response_model=List[DatabaseConfigResponse])
def get_database_configs(db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    return db.query(DatabaseConfig).all()

@router.post("/database-configs", response_model=DatabaseConfigResponse)
def create_database_config(config: DatabaseConfigCreate, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    db_config = DatabaseConfig(**config.model_dump())
    try:
        db.add(db_config)
        db.commit()
        db.refresh(db_config)
        return db_config
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/database-configs/{config_id}", response_model=DatabaseConfigResponse)
def update_database_config(config_id: int, config: DatabaseConfigCreate, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    db_config = db.query(DatabaseConfig).filter(DatabaseConfig.id == config_id).first()
    if not db_config:
        raise HTTPException(status_code=404, detail="Config not found")
    
    for key, value in config.model_dump().items():
        setattr(db_config, key, value)
        
    try:
        db.commit()
        db.refresh(db_config)
        return db_config
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/database-configs/{config_id}")
def delete_database_config(config_id: int, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    config = db.query(DatabaseConfig).filter(DatabaseConfig.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")
    db.delete(config)
    db.commit()
    return {"message": "Config deleted"}

@router.post("/database-configs/test")
def test_database_connection(config: DatabaseConfigCreate, _: User = Depends(get_admin_user)):
    try:
        from sqlalchemy import create_engine
        
        if config.db_type == "mysql":
            url = f"mysql+pymysql://{config.username}:{config.password}@{config.host}:{config.port}/{config.database}"
        elif config.db_type == "postgresql":
            url = f"postgresql://{config.username}:{config.password}@{config.host}:{config.port}/{config.database}"
        else:
             raise HTTPException(status_code=400, detail="Unsupported database type")
             
        # Create a temporary engine just for testing
        engine = create_engine(url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "success", "message": "Connection successful"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

class TableInfo(BaseModel):
    name: str
    comment: Optional[str] = None

@router.get("/database-configs/{config_id}/tables", response_model=List[TableInfo])
def get_database_tables(config_id: int, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    db_config = db.query(DatabaseConfig).filter(DatabaseConfig.id == config_id).first()
    if not db_config:
        raise HTTPException(status_code=404, detail="Config not found")
        
    try:
        from sqlalchemy import create_engine, inspect
        
        if db_config.db_type == "mysql":
            url = f"mysql+pymysql://{db_config.username}:{db_config.password}@{db_config.host}:{db_config.port}/{db_config.database}"
        elif db_config.db_type == "postgresql":
            url = f"postgresql://{db_config.username}:{db_config.password}@{db_config.host}:{db_config.port}/{db_config.database}"
        else:
             raise HTTPException(status_code=400, detail="Unsupported database type")
             
        engine = create_engine(url)
        inspector = inspect(engine)
        table_names = inspector.get_table_names()
        
        tables = []
        for name in table_names:
            comment = None
            try:
                # Safely attempt to get comment
                comment_dict = inspector.get_table_comment(name)
                if comment_dict:
                    comment = comment_dict.get('text')
            except Exception:
                pass
            tables.append(TableInfo(name=name, comment=comment))
            
        return tables
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Asset Management ---
ASSETS_DIR = "assets"

class AssetFile(BaseModel):
    name: str
    size: int
    path: str

@router.get("/assets", response_model=List[AssetFile])
def list_assets(_: User = Depends(get_admin_user)):
    files = []
    abs_assets_dir = os.path.abspath(ASSETS_DIR)
    if not os.path.exists(abs_assets_dir):
        return []

    for root, _, filenames in os.walk(abs_assets_dir):
        for filename in filenames:
            filepath = os.path.join(root, filename)
            rel_path = os.path.relpath(filepath, abs_assets_dir)
            size = os.path.getsize(filepath)
            files.append(AssetFile(name=filename, size=size, path=rel_path))
    return files

@router.post("/assets")
async def upload_asset(file: UploadFile = File(...), _: User = Depends(get_admin_user)):
    uploads_dir = os.path.join(ASSETS_DIR, "uploads")
    os.makedirs(uploads_dir, exist_ok=True)
    
    file_location = os.path.join(uploads_dir, file.filename)
    
    with open(file_location, "wb+") as file_object:
        shutil.copyfileobj(file.file, file_object)
    
    return {"info": f"file '{file.filename}' saved at '{file_location}'"}

@router.delete("/assets/{path:path}")
def delete_asset(path: str, _: User = Depends(get_admin_user)):
    abs_assets_dir = os.path.abspath(ASSETS_DIR)
    safe_path = os.path.normpath(os.path.join(abs_assets_dir, path))
    
    if not safe_path.startswith(abs_assets_dir):
        raise HTTPException(status_code=403, detail="Invalid path")
    
    if os.path.exists(safe_path) and os.path.isfile(safe_path):
        os.remove(safe_path)
        return {"message": "File deleted"}
    raise HTTPException(status_code=404, detail="File not found")

# --- Knowledge Graph Management ---

from src.models.admin import KnowledgeGraph
from datetime import datetime

class KnowledgeGraphResponse(BaseModel):
    id: int
    name: str
    status: str
    database_id: int
    table_names: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_by_name: Optional[str] = None
    
    class Config:
        from_attributes = True

class KnowledgeGraphUpdate(BaseModel):
    name: str

@router.get("/knowledge-graphs", response_model=List[KnowledgeGraphResponse])
def get_knowledge_graphs(db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    kgs = db.query(KnowledgeGraph).order_by(KnowledgeGraph.created_at.desc()).all()
    for kg in kgs:
        if kg.user:
            kg.created_by_name = kg.user.username
    return kgs

@router.put("/knowledge-graphs/{kg_id}", response_model=KnowledgeGraphResponse)
def update_knowledge_graph(kg_id: int, kg_update: KnowledgeGraphUpdate, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    kg = db.query(KnowledgeGraph).filter(KnowledgeGraph.id == kg_id).first()
    if not kg:
        raise HTTPException(status_code=404, detail="Knowledge Graph not found")
    
    kg.name = kg_update.name
    db.commit()
    db.refresh(kg)
    return kg

@router.delete("/knowledge-graphs/{kg_id}")
def delete_knowledge_graph(kg_id: int, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    kg = db.query(KnowledgeGraph).filter(KnowledgeGraph.id == kg_id).first()
    if not kg:
        raise HTTPException(status_code=404, detail="Knowledge Graph not found")
    
    # Note: This only deletes the record. Deleting actual graph data from Graphiti/Neo4j is complex
    # and might require a specialized tool if data segregation is not supported.
    # For now, we just delete the record.
    db.delete(kg)
    db.commit()
    return {"message": "Knowledge Graph deleted"}

@router.get("/knowledge-graphs/{kg_id}/graph")
async def get_knowledge_graph_data(
    kg_id: int, 
    node_id: Optional[str] = None, 
    mode: str = "init", # init, expand, focus
    db: Session = Depends(get_db), 
    _: User = Depends(get_admin_user)
):
    kg = db.query(KnowledgeGraph).filter(KnowledgeGraph.id == kg_id).first()
    if not kg:
        raise HTTPException(status_code=404, detail="Knowledge Graph not found")
    
    # Get associated database config to determine group_id
    db_config = db.query(DatabaseConfig).filter(DatabaseConfig.id == kg.database_id).first()
    if not db_config:
        raise HTTPException(status_code=404, detail="Associated Database Config not found")
        
    graphiti = get_graphiti_client()
    if not graphiti:
        raise HTTPException(status_code=500, detail="Graphiti client not available")
    
    group_id = db_config.database
    
    try:
        records = []
        
        # Helper to run query
        async def run_query(q, params=None, db_name=None):
            kwargs = params or {}
            if db_name:
                kwargs['database_'] = db_name
            return await graphiti.driver.execute_query(q, **kwargs)

        if mode == "focus" and node_id:
            # Focus Mode
            # Ensure we get the node itself even if isolated, then paths
            query = """
            MATCH (n)
            WHERE n.uuid = $node_id OR elementId(n) = $node_id
            OPTIONAL MATCH path = (n)-[*1..3]-(m)
            RETURN n, path LIMIT 300
            """
            # Try specific DB first
            try:
                records, _, _ = await run_query(query, {"node_id": node_id}, group_id)
            except Exception:
                records = []
            
            if not records:
                # Try default DB
                records, _, _ = await run_query(query, {"node_id": node_id})
            
        elif mode == "expand" and node_id:
            # Expand Mode
            query = """
            MATCH (n)-[r]-(m)
            WHERE (n.uuid = $node_id OR elementId(n) = $node_id)
            RETURN n, r, m LIMIT 100
            """
            try:
                records, _, _ = await run_query(query, {"node_id": node_id}, group_id)
            except Exception:
                records = []
                
            if not records:
                records, _, _ = await run_query(query, {"node_id": node_id})
            
        else:
            # Init / Global view
            # Strategy 1: Specific Database
            query_db = """
            MATCH (n:Entity)-[r]->(m:Entity)
            RETURN n, r, m
            LIMIT 300
            """
            try:
                records, _, _ = await run_query(query_db, {}, group_id)
            except Exception:
                # Database might not exist or other error
                records = []
            
            # Strategy 2: Default Database via Episodic Group ID
            if not records:
                query_default = """
                MATCH (e:Episodic {group_id: $group_id})-[:MENTIONS]->(n:Entity)
                OPTIONAL MATCH (n)-[r]-(m:Entity)
                RETURN n, r, m
                LIMIT 300
                """
                records, _, _ = await run_query(query_default, {"group_id": group_id})
        
        unique_nodes = {}
        links = []
        
        def process_node(n):
            if not n: return None
            n_props = dict(n.items())
            n_id = n_props.get('uuid', n.element_id)
            n_label = list(n.labels)[0] if n.labels else "Node"
            
            if n_id not in unique_nodes:
                unique_nodes[n_id] = {
                    "id": n_id,
                    "label": n_label, 
                    "labels": list(n.labels),
                    "properties": n_props,
                    "color": "#3b82f6" if "Entity" in n.labels else ("#10b981" if "Episodic" in n.labels else "#f59e0b"),
                    "val": 5
                }
            return n_id

        for record in records:
            # Handle 'path' return type from focus query
            if 'path' in record:
                # Always process the center node if explicitly returned
                if 'n' in record:
                    process_node(record['n'])
                    
                path = record['path']
                if path:
                    for n in path.nodes:
                        process_node(n)
                    for r in path.relationships:
                        start_node_id = process_node(r.start_node)
                        end_node_id = process_node(r.end_node)
                        if start_node_id and end_node_id:
                            links.append({
                                "source": start_node_id,
                                "target": end_node_id,
                                "type": r.type,
                                "properties": dict(r.items())
                            })
            else:
                # Standard n, r, m return
                n = record.get('n')
                m = record.get('m')
                r = record.get('r')
                
                n_id = process_node(n)
                m_id = process_node(m)
                
                if r and n_id and m_id:
                     links.append({
                        "source": n_id,
                        "target": m_id,
                        "type": r.type,
                        "properties": dict(r.items())
                    })
                elif n_id:
                    # Just node, no link (e.g. from Episodic MENTIONS without further connections)
                    pass
            
        return {"nodes": list(unique_nodes.values()), "links": links}
        
    except Exception as e:
        import logging
        logging.error(f"Graph query error: {e}")
        # Return empty instead of error to avoid breaking UI if just no data
        return {"nodes": [], "links": []}
