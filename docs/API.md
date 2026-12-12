# Connect to the local API

Start a model and keep its terminal open. Use a second terminal for the checks below. The default server listens on the same computer at `127.0.0.1:8080`.

## Test with Python

Save [check_api.py](https://raw.githubusercontent.com/seanyourhighness/L0xRE-Runtime/main/examples/check_api.py) in your working folder. It uses the Python standard library and connects only to the local server. The first command lists the base URL and model ID. The second also sends a short prompt and prints the reply.

```bash
python3 check_api.py
python3 check_api.py --chat
```

On Windows use `py -3 check_api.py --chat` or `python check_api.py --chat`. Add `--port 8190` if you started the server on port 8190. In a repository checkout the file is under `examples/`.

## Configure an OpenAI-compatible client

| Field | Value |
| --- | --- |
| Base URL | `http://127.0.0.1:8080/v1` |
| Model | Copy `data[0].id` from [GET /v1/models](http://127.0.0.1:8080/v1/models) |
| API key | Leave blank for the default local server. If the client requires a value, use `local`. If you enabled authentication, use your configured key in the client. |

The Python check and the examples below assume default local access. Clients that append `/v1` themselves need `http://127.0.0.1:8080`. Keep the loopback address for local use.

## Send a chat request

**PowerShell**

```powershell
$base = 'http://127.0.0.1:8080/v1'
$id = (Invoke-RestMethod "$base/models").data[0].id
$body = @{
  model = $id
  messages = @(@{ role = 'user'; content = 'Name two moons of Mars.' })
  stream = $false
} | ConvertTo-Json -Depth 5
$response = Invoke-RestMethod "$base/chat/completions" -Method Post -ContentType 'application/json' -Body $body
$response.choices[0].message.content
```

**Bash with curl and jq**

```bash
base=http://127.0.0.1:8080/v1
model=$(curl -fsS "$base/models" | jq -er '.data[0].id')
jq -n --arg model "$model" '{model:$model, messages:[{role:"user", content:"Name two moons of Mars."}], stream:false}' |
  curl -fsS "$base/chat/completions" -H 'Content-Type: application/json' --data-binary @- |
  jq -r '.choices[0].message.content'
```

A successful reply should name Phobos and Deimos. If the connection fails, check [server readiness and port problems](FAQ.md#why-cant-my-client-connect).

[Back to the user guide](README.md)
