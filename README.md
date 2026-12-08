# Danilo Carvalho · AI Engineering Portfolio

A bilingual portfolio for AI engineering internships. The home page connects my experience teaching sociology in Brazil with my work in computer vision and natural language processing. Select **EN** or **PT** to switch languages on the same project.

| Project | What you can inspect | Evaluation scope |
| --- | --- | --- |
| **[Forma](journal/forma/index.html)** | A visual product search demo, Python code, trained weights, executed notebook and pilot report | The hybrid ranker placed the target style first for 16 of 16 held-out synthetic product queries. |
| **[Lume](journal/lume/index.html)** | A Portuguese voice assistant, recorded commands, a text classifier, an executed notebook and the user guide | The text classifier labeled 56 of 60 held-out requests correctly. Fixed-command audio tests are reported separately. |

The journal features personal projects, a study note and a reflection on teaching. Each entry has a shareable page in both language editions. Contact: **dancrv.fx@gmail.com**.

## Abrir no computador

Extraia o ZIP em uma pasta. Clique duas vezes em **COMECE-AQUI.html** para ver o guia em português ou em **index.html** para abrir o portfólio. A edição em português fica em **pt/index.html**. As duas demonstrações originais têm interface em português.

## Publicar a primeira versão no GitHub Pages

1. Crie um repositório público na sua conta. Use a ramificação `main` e marque a opção de criar um README para iniciar o repositório. Um nome possível é `ai-portfolio`.
2. Em **Settings → Pages → Build and deployment**, escolha **GitHub Actions** em **Source**.
3. Na aba **Code**, use **Add file → Upload files**. Envie o conteúdo **extraído** da pasta, mantendo a estrutura. `build.py`, `assets`, `content` e `templates` devem aparecer na raiz do repositório. Confirme em **Commit changes**. Quem usa o GitHub Desktop também pode copiar o conteúdo para a pasta clonada, fazer o commit na `main` e clicar em **Push origin**.
4. Confira se **.github/workflows/pages.yml** está no repositório. O navegador pode omitir pastas iniciadas por ponto. Se isso acontecer, escolha **Add file → Create new file**, digite `.github/workflows/pages.yml` como nome e cole o fluxo exato disponível em **COMECE-AQUI.html** ou no próprio arquivo extraído. Confirme o commit.
5. Abra **Actions → Publish portfolio to GitHub Pages**. O fluxo roda a cada envio à `main`. Para iniciar manualmente, use **Run workflow**. Ao terminar com sucesso, o endereço público aparece em **Settings → Pages → Visit site**. O gerador adapta os links tanto para um domínio pessoal quanto para o endereço com o nome do repositório.

[Documentação do GitHub Pages](https://docs.github.com/pt/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

A data se refere à publicação do artigo. As notas sobre docência e avaliação são textos de portfólio baseados na trajetória e nos projetos. Os estudos de caso descrevem pilotos pessoais.

## Arquivos do projeto

| Caminho | Função |
| --- | --- |
| `content/posts/` | Um JSON por publicação, com texto, categoria, fotos e evidências |
| `content/en.json`, `content/pt.json` | Textos de navegação, apresentação e trajetória |
| `assets/` | Estilos, scripts, imagens e fontes locais |
| `demos/`, `evidence/` | Aplicativos originais, currículo em inglês, PDFs, notebooks e pacotes completos dos projetos |
| `templates/`, `build.py` | Geração do HTML das duas línguas e das páginas de artigo |
| `.github/workflows/pages.yml` | Gera o site e publica no GitHub Pages |

Para conferir uma edição localmente, use Python 3.10 ou superior. Na pasta do projeto execute `python build.py` (ou `py build.py` no Windows) e abra `dist/index.html`. A biblioteca padrão do Python é suficiente. O HTML pré-gerado da raiz é a prévia da versão entregue. O workflow usa sempre os textos, dados e templates atuais e publica o conteúdo novo de `dist/`.

A imagem conceitual da abertura representa óptica de visão computacional. A capa do Forma usa fotos do catálogo sintético e resultados da busca. A capa do Lume usa o sinal de uma gravação presente no projeto. A fonte Roboto inclui sua licença em `assets/fonts/LICENSE.txt`.
