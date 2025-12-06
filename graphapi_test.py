import requests
import msal
import json
from datetime import datetime, timedelta
import os

# アプリケーション設定（環境変数から取得）
client_id = os.environ.get("AZURE_CLIENT_ID")
client_secret = os.environ.get("AZURE_CLIENT_SECRET")
tenant_id = os.environ.get("AZURE_TENANT_ID")

if not all([client_id, client_secret, tenant_id]):
    raise RuntimeError(
        "AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, AZURE_TENANT_ID の環境変数を設定してください"
    )

# 以下で環境変数に値を登録
# $env:AZURE_CLIENT_ID = "your-client-id"
# $env:AZURE_CLIENT_SECRET = "your-client-secret"
# $env:AZURE_TENANT_ID = "your-tenant-id"

authority = f"https://login.microsoftonline.com/{tenant_id}"

# アクセストークンの取得
app = msal.ConfidentialClientApplication(
    client_id=client_id,
    client_credential=client_secret,
    authority=authority
)

# Microsoft Graph APIのスコープを指定
scopes = ["https://graph.microsoft.com/.default"]
result = app.acquire_token_for_client(scopes=scopes)

if "access_token" in result:
    access_token = result["access_token"]
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Authorization': f"Bearer {access_token}"
    }
    
    # ステップ1: Microsoft Graph APIを使用してアラート情報を取得
    print("=== アラート情報の取得 ===")
    alerts_url = "https://graph.microsoft.com/v1.0/security/alerts"
    
    # 最新の5件のアラートを取得
    params = {
        "$top": 5
    }
    
    alerts_response = requests.get(alerts_url, headers=headers, params=params)
    print(f"アラート取得ステータスコード: {alerts_response.status_code}")
    
    # 206コード（Partial Content）も成功として処理
    if alerts_response.status_code == 200 or alerts_response.status_code == 206:
        # Warningヘッダーが存在する場合、表示（部分的な応答の詳細を含む）
        if 'Warning' in alerts_response.headers:
            print(f"警告: {alerts_response.headers['Warning']}")
            
        alerts_data = alerts_response.json()
        alerts = alerts_data.get('value', [])
        print(f"取得したアラート数: {len(alerts)}")
        
        # レスポンスの全体を確認（デバッグ用）
        print("レスポンス構造:")
        print(json.dumps(alerts_data, indent=2)[:1000] + "...")  # 最初の1000文字のみ表示
        
        # アラートがある場合、処理を続行
        if alerts:
            # アラートの詳細を表示
            for alert in alerts:
                print(f"\nアラートID: {alert.get('id')}")
                print(f"タイトル: {alert.get('title', 'タイトルなし')}")
                print(f"重要度: {alert.get('severity', '不明')}")
                
                # アラートの構造をより詳細に表示（デバッグ用）
                print("アラート構造:")
                print(json.dumps(alert, indent=2)[:500] + "...")  # 最初の500文字のみ表示
            
            # ステップ2: KQLクエリを実行する単純な例
            print("\n=== 高度な脅威ハンティングクエリの実行 ===")
            hunting_url = "https://graph.microsoft.com/v1.0/security/runHuntingQuery"
            
            # シンプルな汎用クエリ（デバイスプロセスイベントの最新10件を取得）
            kql_query = """
            DeviceProcessEvents
            | where Timestamp > ago(24h)
            | project Timestamp, DeviceName, FileName, ProcessCommandLine
            | order by Timestamp desc
            | limit 10
            """
            
            print(f"実行するKQLクエリ:\n{kql_query}")
            
            # ハンティングクエリのリクエストボディ
            hunting_body = {
                "Query": kql_query
            }
            
            # ハンティングクエリを実行
            hunting_response = requests.post(hunting_url, headers=headers, json=hunting_body)
            print(f"ハンティングクエリステータスコード: {hunting_response.status_code}")
            
            if hunting_response.status_code == 200 or hunting_response.status_code == 206:
                hunting_results = hunting_response.json()
                
                # レスポンスの全体を確認（デバッグ用）
                print("ハンティングレスポンス構造:")
                print(json.dumps(hunting_results, indent=2)[:1000] + "...")  # 最初の1000文字のみ表示
                
                # スキーマと結果が含まれている場合に処理
                if 'schema' in hunting_results:
                    schema = hunting_results.get('schema', [])
                    print("\nスキーマ情報:")
                    for column in schema:
                        print(f"{column.get('name')} ({column.get('type')})")
                
                if 'results' in hunting_results:
                    results = hunting_results.get('results', [])
                    print(f"\n取得した結果数: {len(results)}")
                    
                    for idx, result in enumerate(results[:5]):  # 最初の5件のみ表示
                        print(f"\n結果 {idx+1}:")
                        for key, value in result.items():
                            print(f"  {key}: {value}")
                else:
                    print("結果がありません")
            else:
                print("ハンティングクエリの実行に失敗しました")
                print(hunting_response.text)
        else:
            print("分析対象のアラートがありません")
    else:
        print(f"アラート取得エラー: {alerts_response.status_code}")
        print(alerts_response.text)
else:
    print(f"トークン取得エラー: {result.get('error')}")
    print(f"エラー説明: {result.get('error_description')}")