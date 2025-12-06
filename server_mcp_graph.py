# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "requests>=2,<3",
#     "msal>=1.20.0,<2",
#     "fastapi>=0.95.0,<1",
#     "uvicorn>=0.21.1,<1",
# ]
# ///

import os
import logging
import requests
from typing import Dict, List, Optional, Any
import msal
import uvicorn
from fastapi import FastAPI, HTTPException, Query

# Azure AD認証のための設定
CLIENT_ID = os.environ.get("AZURE_CLIENT_ID")
CLIENT_SECRET = os.environ.get("AZURE_CLIENT_SECRET")
TENANT_ID = os.environ.get("AZURE_TENANT_ID")

if not all([CLIENT_ID, CLIENT_SECRET, TENANT_ID]):
    raise RuntimeError(
        "AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, AZURE_TENANT_ID の環境変数が設定されていません"
    )

# 以下で環境変数に値を登録
# $env:AZURE_CLIENT_ID = "your-client-id"
# $env:AZURE_CLIENT_SECRET = "your-client-secret"
# $env:AZURE_TENANT_ID = "your-tenant-id"

AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
SCOPE = ["https://graph.microsoft.com/.default"]
GRAPH_BASE_URL = "https://graph.microsoft.com/v1.0"

# ログの設定
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# FastAPIアプリケーションの作成
app = FastAPI(title="MDE MCP Server")

# 認証情報クライアントの初期化
app.state.msal_app = msal.ConfidentialClientApplication(
    CLIENT_ID, authority=AUTHORITY, client_credential=CLIENT_SECRET
)

def get_access_token():
    """Microsoft Graph APIの呼び出しに使用するアクセストークンを取得します"""
    result = app.state.msal_app.acquire_token_silent(SCOPE, account=None)
    if not result:
        logger.info("トークンをキャッシュから取得できませんでした。新しいトークンを取得します。")
        result = app.state.msal_app.acquire_token_for_client(scopes=SCOPE)
    
    if "access_token" not in result:
        logger.error(f"トークン取得エラー: {result.get('error')}")
        logger.error(f"エラーの説明: {result.get('error_description')}")
        raise HTTPException(status_code=500, detail="アクセストークンを取得できませんでした")
    
    return result["access_token"]

@app.get("/", response_model=Dict[str, str])
async def root():
    """サーバーが実行中かどうかを確認するためのルート"""
    return {"status": "MDE MCP Server is running"}

@app.get("/alerts", response_model=List[Dict[str, Any]])
async def get_alerts(limit: Optional[int] = 10, filter_query: Optional[str] = None):
    """MDEのアラートを取得します"""
    try:
        token = get_access_token()
        headers = {"Authorization": f"Bearer {token}"}
        url = f"{GRAPH_BASE_URL}/security/alerts"
        
        params = {"$top": limit}
        if filter_query:
            params["$filter"] = filter_query
            
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response.json().get("value", [])
    except requests.exceptions.RequestException as e:
        logger.error(f"アラート取得エラー: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Graph APIからアラートを取得できませんでした: {str(e)}")

@app.get("/run_hunting_query", response_model=Dict[str, Any])
async def run_hunting_query(query: str):
    """Advanced Huntingクエリを実行します"""
    try:
        if not query:
            raise HTTPException(status_code=400, detail="クエリパラメータが必要です")
            
        token = get_access_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        url = f"{GRAPH_BASE_URL}/security/runHuntingQuery"
        
        data = {
            "Query": query
        }
        
        logger.info(f"実行するクエリ: {query}")
        logger.info(f"Graph APIに送信するデータ: {data}")
        
        response = requests.post(url, headers=headers, json=data)
        
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"ハンティングクエリ実行エラー: {str(e)}")
        if hasattr(e, 'response') and e.response is not None:
            logger.error(f"エラー詳細: {e.response.text}")
        raise HTTPException(status_code=500, detail=f"ハンティングクエリの実行に失敗しました: {str(e.response.text)}")

def start_server(host: str = "127.0.0.1", port: int = 8082):
    """サーバーを起動します"""

    logger.info(f"MDE MCP Serverを起動しています: http://{host}:{port}")
    uvicorn.run(app, host=host, port=port)

if __name__ == "__main__":
    start_server()