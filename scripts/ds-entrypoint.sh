#!/bin/bash
set -euo pipefail

# Document Server 9.4 may request desktop index_loader.html (missing). Map to index.html.
for editor in documenteditor spreadsheeteditor presentationeditor; do
  dir="/var/www/onlyoffice/documentserver/web-apps/apps/${editor}/main"
  if [[ -f "${dir}/index.html" && ! -e "${dir}/index_loader.html" ]]; then
    ln -sfr "${dir}/index.html" "${dir}/index_loader.html"
  fi
done

# Remove built-in AI plugin so the AI ribbon tab does not appear
rm -rf "/var/www/onlyoffice/documentserver/sdkjs-plugins/{9DC93CDB-B576-4F0C-B55E-FCC9C48DD007}"

exec /app/ds/run-document-server.sh
