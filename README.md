# MDE MCP Server (Microsoft Defender for Endpoint MCP Integration)

このリポジトリは **Microsoft Defender for Endpoint (MDE)** と **Microsoft Graph API** を利用し、
Claude Desktop から MCP (Model Context Protocol) 経由で **アラート取得** および **Advanced Hunting (KQL)** を実行するためのサンプル実装です。

---

## 構成概要

```
[Claude Desktop]
      │  (MCP)
      ▼
[bridge_mcp_graph.py]
      │  (HTTP / localhost)
      ▼
[server_mcp_graph.py]
      │
      ▼
[Microsoft Graph API]
      ├─ /security/alerts
      └─ /security/runHuntingQuery
```

- **server_mcp_graph.py**  
  FastAPI ベースのローカルサーバー。Azure AD で認証し、Microsoft Graph API を呼び出します。

- **bridge_mcp_graph.py**  
  MCP Tool を提供するブリッジ。Claude Desktop からの要求を server 側へ中継します。

- **claude_desktop_config.json**  
  Claude Desktop 用の MCP 設定例です。

- **graphapi_test.py**  
  Graph API 単体動作確認用のテストスクリプトです。

---

## 必要要件

- Python **3.10 以上**
- Windows（PowerShell）
- Microsoft Defender for Endpoint ライセンス
- Azure AD (App Registration)

---

## 必要な Graph API 権限

Azure AD アプリに以下の **Application permissions** を付与してください。

- `SecurityEvents.Read.All`
- `AdvancedHunting.Read.All`

> ⚠️ 権限付与後、**Admin consent** を必ず実行してください。

---

## 環境変数の設定（Windows / PowerShell）

このプロジェクトでは **認証情報をソースコードに直接書きません**。
以下の環境変数を設定してください。

### 一時的（PowerShell セッションのみ）

```powershell
$env:AZURE_CLIENT_ID = "your-client-id"
$env:AZURE_CLIENT_SECRET = "your-client-secret"
$env:AZURE_TENANT_ID = "your-tenant-id"
```

### 永続的（ユーザー環境変数）

```powershell
setx AZURE_CLIENT_ID "your-client-id"
setx AZURE_CLIENT_SECRET "your-client-secret"
setx AZURE_TENANT_ID "your-tenant-id"
```

> 新しく開いた PowerShell から有効になります。

---

## サーバーの起動

### 1. MDE MCP Server を起動

```powershell
python server_mcp_graph.py
```

デフォルトでは以下で待ち受けます。

- http://127.0.0.1:8082

---

### Claude Desktop の起動

Claude Desktop を起動すると、設定された MCP Server が**自動的に起動**されます。

- `bridge_mcp_graph.py` を手動で実行する必要はありません
- Claude Desktop が `claude_desktop_config.json` を参照して自動起動します

> Note:
> `bridge_mcp_graph.py` は通常 Claude Desktop により自動起動されます。
> デバッグ目的で単体起動したい場合のみ、手動実行してください。

---

## Claude Desktop 設定例

```json
{
  "mcpServers": {
    "mde": {
      "command": "python",
      "args": [
        "%USERPROFILE%\\ドキュメント\\MDE_MCP\\bridge_mcp_graph.py",
        "--mde-server",
        "http://127.0.0.1:8082/"
      ]
    }
  }
}
```

> ⚠️ Windows 環境を前提としています。macOS / Linux の場合はパスを調整してください。

---

## MCP Tools

### get_alerts

MDE のアラートを取得します。

**Parameters**
- `limit` (int): 取得数
- `filter_query` (string, optional): OData フィルター

---

### run_hunting_query

Advanced Hunting (KQL) クエリを実行します。

**Parameters**
- `query` (string): KQL クエリ

---

## セキュリティに関する注意

- **実際の認証情報をソースコードに直接書かないでください**
- このリポジトリのコードは **検証・研究用途** を目的としています
- 本番環境利用時はネットワーク制御・ログ管理を適切に行ってください

---

## ライセンス

MIT License

---

## 免責事項

本コードを使用したことによって生じたいかなる損害についても、作成者は責任を負いません。
自己責任で利用してください。

