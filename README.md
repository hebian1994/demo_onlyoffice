# ONLYOFFICE Document Collaboration Demo

Minimal **Application** (Python / FastAPI) + **ONLYOFFICE Document Server** stack for local evaluation.

## Architecture

<p align="center">
  <img src="./docs/architecture-portal-onlyoffice.png" alt="Architecture diagram" width="100%" />
</p>

Editable source: [`docs/architecture-portal-onlyoffice.drawio`](./docs/architecture-portal-onlyoffice.drawio) (re-export PNG after diagram edits).

## Stack

| Service | Default URL |
|---------|-------------|
| Application | http://localhost:8080 |
| Document Server | http://localhost |

Set `HOST_IP` in `.env` if you open the app via a LAN IP. Editor script URLs follow the browser `Host` header.

## Quick start

```powershell
copy .env.example .env
# edit HOST_IP / secrets if needed
docker compose up -d --build --remove-orphans
```

Health: http://localhost:8080/health

## Demo accounts

| User | Password |
|------|----------|
| `admin` | `Admin@2026` |
| `zhangsan` | `Zhang@2026` |
| `lisi` | `Lisi@2026!` |

## Language

- Default: `.env` → `APP_LANG=en` (`zh-CN` / `id`)
- Per session: language selector on login / library pages

## Notes

- Application owns auth, file storage, JWT issuance, and the save callback
- Document Server owns editing / co-authoring
- Browser loads the editor SDK from Document Server (`/web-apps/apps/api/documents/api.js`)
- AI plugin is disabled (entrypoint + editor config)

## License note

ONLYOFFICE Document Server has its own license terms. This demo Application code is provided as-is for learning and evaluation.
