from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from src.database import get_db
from src.models.system import SystemSetting
from src.models.user import User
from src.api.dependencies import get_current_user

router = APIRouter(prefix="/api/system", tags=["system"])

class SettingUpdate(BaseModel):
    value: str

@router.get("/settings")
def get_settings(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not authorized")
    settings = db.query(SystemSetting).all()
    result = {}
    for s in settings:
        result[s.key] = s.value
    return result

@router.put("/settings/{key}")
def update_setting(key: str, setting: SettingUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    db_setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not db_setting:
        db_setting = SystemSetting(key=key, value=setting.value)
        db.add(db_setting)
    else:
        db_setting.value = setting.value
    
    db.commit()
    return {"message": "Setting updated", "key": key, "value": setting.value}

@router.get("/config")
def get_public_config(db: Session = Depends(get_db)):
    """
    Get public system configuration.
    """
    reg_setting = db.query(SystemSetting).filter(SystemSetting.key == "registration_enabled").first()
    # Default to True if not set
    is_enabled = True
    if reg_setting and reg_setting.value:
        is_enabled = reg_setting.value.lower() == "true"
        
    return {"registration_enabled": is_enabled}
