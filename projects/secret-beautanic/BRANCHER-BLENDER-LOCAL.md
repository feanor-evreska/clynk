# Brancher le poste 3D à la session cloud « Secret Beautanic »

À coller dans une session Claude Code **locale** sur le poste qui a Blender (C-Lynk_3D, ou ClementNew en secours).
But : que la session mère (cloud) puisse piloter Blender sur ce poste via Remote Control, sans bloquer Clément.

---

## Partie 1 – Pour Clément (2 min, dans l'app, la session locale ne peut pas le faire)

1. Mets à jour **Claude Desktop** (menu Claude → Rechercher des mises à jour), puis relance l'app.
2. Ouvre **Réglages → Claude Code → Remote Control** :
   - active Remote Control ;
   - autorise les **sessions cloud** à utiliser ce poste (option du type « allow cloud sessions / run commands »).
3. Dans la même page, ajoute le dossier **`~/Documents/Secret-Beautanic`** (la session locale le crée à l'étape 2.1).
   Il ne doit pas être dans un dossier caché (`~/.quelquechose`) ni dans `~/Library`.
4. Ouvre **Blender** et démarre le serveur de l'add-on MCP (panneau latéral N → onglet MCP → « Connect / Start server »).
5. Écris dans la session cloud : **« poste prêt »**.

---

## Partie 2 – Instructions pour la session Claude locale

Tu prépares ce poste pour qu'une autre session (cloud, la « session mère ») le pilote via Remote Control.
Ne change aucun réglage de permissions ou de configuration Claude toi-même : seul Clément le fait dans l'app (partie 1).
Réponds en français, court.

### 2.1 Dossier de travail
```bash
mkdir -p ~/Documents/Secret-Beautanic/{3D,renders,scripts}
```

### 2.2 Vérifier Blender MCP
1. Appelle ton outil Blender MCP (par ex. `get_scene_info` ou `execute_blender_code` avec `import bpy; print(bpy.app.version_string)`).
   Note la version de Blender et le nom exact de l'outil.
2. Trouve comment l'add-on écoute en local. Hypothèse à vérifier (add-on « blender-mcp ») : socket TCP sur `localhost:9876`, messages JSON `{"type": "execute_code", "params": {"code": "..."}}`.
   ```bash
   lsof -nP -iTCP -sTCP:LISTEN | grep -i blender
   ```
   Si le port ou le protocole diffère, lis le code de l'add-on (Blender → Préférences → Add-ons → chemin du fichier) et adapte le script ci-dessous.

### 2.3 Créer le pont `~/Documents/Secret-Beautanic/scripts/blender_bridge.py`
Le pont permet à la session cloud, qui n'a que le terminal de ce dossier, d'envoyer du Python à Blender.
```python
#!/usr/bin/env python3
"""Envoie un script Python à Blender via le socket de l'add-on MCP.
Usage : python3 blender_bridge.py script.py   |   echo "code" | python3 blender_bridge.py -
"""
import json, socket, sys

HOST, PORT = "localhost", int(__import__("os").environ.get("BLENDER_MCP_PORT", 9876))

def send(code: str, timeout: float = 600.0) -> dict:
    payload = json.dumps({"type": "execute_code", "params": {"code": code}}).encode()
    with socket.create_connection((HOST, PORT), timeout=timeout) as s:
        s.sendall(payload)
        buf = b""
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
            try:
                return json.loads(buf.decode())
            except json.JSONDecodeError:
                continue
    return {"status": "error", "message": "réponse vide ou incomplète"}

if __name__ == "__main__":
    src = sys.stdin.read() if len(sys.argv) < 2 or sys.argv[1] == "-" else open(sys.argv[1]).read()
    print(json.dumps(send(src), ensure_ascii=False, indent=2))
```

### 2.4 Tester
```bash
cd ~/Documents/Secret-Beautanic/scripts
echo 'import bpy; print(bpy.app.version_string, bpy.data.filepath)' | python3 blender_bridge.py -
```
Puis un rendu test basse déf (Eevee, 640 × 360) d'un cube, enregistré dans `~/Documents/Secret-Beautanic/renders/test-bridge.png`, et vérifie que le fichier existe.

### 2.5 Dossier Dropbox
Vérifie le chemin local du dossier projet :
`~/CLYNK Dropbox/Projects/Secret-Beautanic/2027/Launch-Kit/design/` (le nom exact du dossier Dropbox peut différer, cherche-le).
Crée-y `3D/` s'il n'existe pas. Écris le chemin trouvé dans le README ci-dessous.

### 2.6 README pour la session cloud
Crée `~/Documents/Secret-Beautanic/README.md` avec :
- version de Blender, nom de l'add-on, port et protocole confirmés ;
- commande exacte qui marche pour le pont ;
- chemin Dropbox local de `design/3D/` ;
- ce qui n'a PAS marché.

### 2.7 Rapport à Clément
En 5 lignes : pont OK ou non, test de rendu OK ou non, et ce qui reste à faire dans l'app (partie 1).

---

## Partie 3 – Ensuite (session cloud)
Clément écrit « poste prêt » dans la session mère. Elle vérifie que le dossier `Secret-Beautanic` est proposé aux sessions cloud, demande l'accès (Clément valide sur le poste), lit `README.md`, puis pilote Blender avec `blender_bridge.py`.
Si le pont ne marche pas : la 3D se fait dans la session locale « SB · 3D coffret presse » (carte déjà proposée), et la session mère garde le suivi.
