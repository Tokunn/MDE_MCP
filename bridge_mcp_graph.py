# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "requests>=2,<3",
#     "mcp>=1.2.0,<2",
# ]
# ///

import sys
import requests
import argparse
import logging
from urllib.parse import urljoin

from mcp.server.fastmcp import FastMCP

DEFAULT_MDE_SERVER = "http://127.0.0.1:8082/"

logger = logging.getLogger(__name__)

mcp = FastMCP("mde-mcp")

# MDE MCPサーバーURLをグローバル変数として初期化
mde_server_url = DEFAULT_MDE_SERVER

def safe_get(endpoint: str, params: dict = None) -> list:
    """
    GETリクエストを実行します（オプションのクエリパラメータ付き）
    """
    if params is None:
        params = {}

    url = urljoin(mde_server_url, endpoint)

    try:
        logger.info(f"GETリクエスト: {url} パラメータ: {params}")
        response = requests.get(url, params=params, timeout=10)
        response.encoding = 'utf-8'
        
        logger.info(f"レスポンスステータス: {response.status_code}")
        
        if response.ok:
            try:
                return response.json()
            except Exception as e:
                logger.error(f"JSONパースエラー: {str(e)}")
                return [f"レスポンスのJSONパースに失敗しました: {str(e)}"]
        else:
            error_detail = response.text.strip()
            logger.error(f"GETリクエストエラー: {response.status_code} - {error_detail}")
            return [f"エラー {response.status_code}: {error_detail}"]
    except Exception as e:
        logger.error(f"リクエスト例外: {str(e)}")
        return [f"リクエスト失敗: {str(e)}"]

@mcp.tool()
def get_alerts(limit: int = 10, filter_query: str = None) -> list:
    """
    MDEのアラートを取得します

    Args:
        limit: 取得するアラートの最大数 (デフォルト: 10)
        filter_query: アラートをフィルタリングするためのOData構文クエリ (オプション)

    Returns:
        アラートのリスト
    """
    params = {"limit": limit}
    if filter_query:
        params["filter_query"] = filter_query
    
    return safe_get("alerts", params)

@mcp.tool()
def run_hunting_query(query: str) -> dict:
    """
    Advanced Huntingクエリを実行します

    Args:
        query: 実行するKQLクエリ

    Returns:
        クエリの結果
    """
    if not query:
        return {"error": "クエリは必須です"}
    
    # GETリクエストに変更
    params = {"query": query}
    return safe_get("run_hunting_query", params)

def main():
    parser = argparse.ArgumentParser(description="MDE用MCPサーバー")
    parser.add_argument("--mde-server", type=str, default=DEFAULT_MDE_SERVER,
                        help=f"MDE MCPサーバーURL, デフォルト: {DEFAULT_MDE_SERVER}")
    parser.add_argument("--mcp-host", type=str, default="127.0.0.1",
                        help="MCPサーバーを実行するホスト (sseの場合のみ使用), デフォルト: 127.0.0.1")
    parser.add_argument("--mcp-port", type=int, default=8083,
                        help="MCPサーバーを実行するポート (sseの場合のみ使用), デフォルト: 8083")
    parser.add_argument("--transport", type=str, default="stdio", choices=["stdio", "sse"],
                        help="MCPの通信プロトコル, デフォルト: stdio")
    args = parser.parse_args()
    
    # グローバル変数を適切に更新
    global mde_server_url
    if args.mde_server:
        mde_server_url = args.mde_server
    
    if args.transport == "sse":
        try:
            # ログの設定
            log_level = logging.INFO
            logging.basicConfig(level=log_level)
            logging.getLogger().setLevel(log_level)

            # MCP設定の構成
            mcp.settings.log_level = "INFO"
            mcp.settings.host = args.mcp_host
            mcp.settings.port = args.mcp_port

            logger.info(f"MDE MCPサーバーに接続しています: {mde_server_url}")
            logger.info(f"MCPサーバーを開始しています: http://{mcp.settings.host}:{mcp.settings.port}/sse")
            logger.info(f"使用する通信プロトコル: {args.transport}")

            mcp.run(transport="sse")
        except KeyboardInterrupt:
            logger.info("ユーザーによってサーバーが停止されました")
    else:
        mcp.run()
        
if __name__ == "__main__":
    main()