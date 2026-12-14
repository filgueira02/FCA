
## Edição de vídeo (memória)
- Usuário(a): escritório de advocacia (direito previdenciário). Edita Reels verticais do Dr. sobre aposentadoria/INSS.
- Para editar vídeo, usar a skill **/editar-video** (`/home/user/.claude/skills/editar-video/`): faster-whisper large-v3 + ffmpeg + Pillow, no estilo EDIT.IA PRO.
- Estilo aprovado ("ótimo"):
  - legenda palavra por palavra em dourado #F5B731 com azul-marinho #0A1B34, fonte Inter Black;
  - gancho no topo, "RMI" como palavra de impacto, painel com checklist no layout dividido, tiles de fórmula, carimbo vermelho;
  - zoom nos pontos-chave;
  - voz tratada a −14 LUFS, trilha suave com ducking e SFX.
- Hosts liberados na rede: editiapro.com, huggingface.co, cdn-lfs.hf.co, cas-bridge.xethub.hf.co, cas-server.xethub.hf.co, us.aws.cdn.hf.co (usar HF_HUB_DISABLE_XET=1).
- Sempre retranscrever depois dos cortes para garantir que nenhuma palavra sumiu, e avisar sobre trechos de legenda duvidosos e imprecisões jurídicas.
- Último vídeo entregue: /home/user/Dr_RMI_editado.mp4 (RMI / renda mensal inicial, 34 s).
