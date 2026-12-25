# App de celular feito com a Vetor

**Sim, dá para fazer app de celular com a Vetor.** O caminho que já
funciona hoje é o **app instalável (PWA)**: você escreve a tela com
`pagina { ... }`, coloca uma linha `app(...)` no programa, e a Vetor
gera sozinha tudo que o celular precisa para tratar aquilo como
aplicativo de verdade:

- **ícone na tela inicial** do Android, com o nome e a cor do seu app;
- abre em **tela cheia**, sem a barra do navegador, igual app comum;
- **funciona offline**: a tela e a última lista de produtos ficam
  guardadas no celular;
- **atualiza sozinho**: mudou o programa no servidor, o app pega a
  versão nova na próxima abertura com internet.

Exemplo pronto: `exemplos/app-loja.vt` — a Loja do Cleiton como app,
com produtos, adicionar e apagar, salvando no banco SQLite.

## Como transformar seu programa em app

É uma linha, no começo do programa (antes do `iniciar()`):

```vetor
servidor(8080)
app("Loja do Cleiton", "#16a34a", "Programas feitos por mim")

pagina "/" {
    titulo "Loja do Cleiton"
    texto "Bem-vindo!"
}
iniciar()
```

- `app("Nome do App", "#cor")` — nome que aparece embaixo do ícone e
  cor principal (a cor também vira o tema da tela).
- A descrição é opcional.
- Em inglês também vale: `app("Cleiton's Store", "#16a34a")`.
- Com isso, o servidor da Vetor passa a entregar também
  `manifest.json` (nome, ícone, tela cheia), `sw.js` (o service
  worker, que guarda a tela para abrir offline) e os ícones
  `icone-192.png` / `icone-512.png`, desenhados na hora na cor do app.
- A tela ganha o botão **Instalar app**, que aparece quando o
  navegador oferece a instalação.

## Como instalar no celular Android (passo a passo)

O Chrome só oferece "Instalar app" em endereço **seguro (HTTPS)** —
ou em `localhost`, que é o próprio aparelho. Então o caminho é:

1. **Coloque o app num endereço HTTPS.** Opções: hospedar a pasta
   exportada (veja abaixo) num serviço gratuito com HTTPS, ou rodar o
   servidor da Vetor num computador/servidor com HTTPS. Só abrir pelo
   IP da rede de casa (`http://192.168...`) **não** libera a
   instalação — o Chrome trata como site comum. Nesse caso ainda dá
   para usar pelo navegador e criar atalho (menu ⋮ →
   *Adicionar à tela inicial*), mas sem o modo offline completo.
2. No celular, abra o endereço do app no **Chrome**.
3. Toque no botão **Instalar app** que aparece na tela — ou no menu
   **⋮** do Chrome → **Instalar app** (em alguns aparelhos aparece
   como *Adicionar à tela inicial* → *Instalar*).
4. Confirme em **Instalar**. O ícone aparece na tela inicial, com o
   nome e a cor que você colocou no `app(...)`.
5. Abra pelo ícone: o app abre em tela cheia, igual aplicativo da
   loja.

Para desinstalar: segure o ícone na tela inicial → **Desinstalar**
(ou arraste para *Remover*), igual qualquer app.

## O que funciona offline

- **Abrir o app sem internet**: a tela abre guardada no celular.
- **Ver os produtos**: a última lista buscada fica guardada e aparece
  offline.
- **Adicionar e apagar produto**: precisa de internet e do servidor
  ligado, porque grava no banco de dados. Sem internet, o app avisa
  o erro na tela e nada se perde no banco.

## Exportar a pasta do app pronta

```bash
python3 vetor.py --exportar-app exemplos/app-loja.vt app-loja-exportado
```

Isso gera a pasta `app-loja-exportado/` com `index.html` (a tela),
`manifest.json`, `sw.js`, os ícones, o programa `app.vt`, o
`vetor.py` e um `INICIAR-APP.bat` para rodar tudo junto no PC.
Hospede essa pasta num endereço HTTPS para instalar no celular, ou
rode o servidor da Vetor e abra o endereço dele.

Atenção honesta: a pasta exportada sozinha é a **tela** do app.
Adicionar/apagar produto usa a API e o banco do servidor da Vetor —
para o sistema completo, o servidor precisa estar rodando (no PC, num
servidor na nuvem ou hospedagem que rode o programa).

## E app de loja (Play Store) e app nativo?

- **Play Store**: o caminho conhecido para app instalável virar app de
  loja é empacotar com **TWA** (Trusted Web Activity) ou
  **Capacitor**, que colocam o mesmo app dentro de um pacote Android
  para publicar. Isso ainda **não** está feito na Vetor — é o próximo
  passo natural do mapa, e exige conta de desenvolvedor do Google
  Play (paga, uma vez) e o endereço HTTPS do app no ar.
- **App nativo** (código Android/iOS de verdade, acesso total a
  câmera, GPS, notificações push): é fase futura do mapa da Vetor,
  junto da máquina virtual e do compilador. Hoje, câmera e GPS pelo
  navegador funcionam em parte via web, mas não é o mesmo que nativo.
- **Notificação push**: o app instalável consegue receber em alguns
  aparelhos, mas a Vetor ainda não tem o envio pronto — não prometa
  isso para cliente por enquanto.

Resumo: **hoje** a Vetor faz app instalável de verdade no Android,
com ícone, tela cheia e offline, a partir de uma linha `app(...)`.
Loja e nativo são os próximos degraus, sem fingir que já existem.
