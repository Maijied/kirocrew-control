# Terms of Use

Effective Date: December 15, 2026

By installing or running **Kiro Crew Control** (`kirocrew-control`), you agree to the following terms:

## 1. Open-Source License
Kiro Crew Control is licensed under the [Apache License 2.0](LICENSE). All source code, documentation, and bundled assets are provided subject to that license.

## 2. Local Execution & User Control
- The backend (`backend/server.py`) and stdio MCP server (`backend/mcp_launch.py`) execute locally on your workstation under your OS user permissions.
- Kiro Crew blocks third-party executable apps until you explicitly approve the app in the Kiro Crew App Store or enable `agent.apps_allow_third_party` in your Kiro Crew configuration.
- Actions that launch Kiro IDE, run terminal chats, run `kirocrew doctor`, or manage `kirocrew.service` are initiated only upon your explicit interaction or configured agent permissions.

## 3. No Warranty & Limitation of Liability
This software is provided **"AS IS"**, without warranties or conditions of any kind, express or implied. In no event shall the authors or copyright holders be liable for any claim, damages, or other liability arising from the use of this software, as detailed in Sections 7 and 8 of the Apache License 2.0.

## 4. Third-Party Software
Kiro Crew, Kiro IDE, `@kirocrew/app-sdk`, GTK4/Libadwaita, and any models or MCP servers invoked on your workstation remain subject to their respective licenses and terms of service.
