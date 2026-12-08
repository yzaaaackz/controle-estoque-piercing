# Controle de estoque para estúdio de piercing

MVP local para controle de estoque de um estúdio de piercing. Cadastra peças, consulta saldo e localização, registra entradas e retiradas e sinaliza necessidade de reposição em texto. Não é um sistema de vendas ou um serviço conectado à internet.

## Executar

Requisitos: Python 3.12, com tkinter e sqlite3 (ambos da biblioteca padrão). Rode `python app.py` com a pasta aberta. No primeiro uso, crie uma senha local; ela não é enviada a nenhum servidor. A sessão bloqueia após dez minutos sem interação.

Para testar sem mexer no estoque real, rode `python app.py --exemplo`. Esse comando usa um banco separado. As peças e os saldos na base de treinamento são apenas exemplos. Para iniciar uma base de teste nova depois de um ensaio, mova o arquivo estoque_teste.sqlite3 para fora da pasta com o programa fechado e abra novamente. Nunca use o banco real para testes.

Roteiro: buscar EX-001 (Argola lisa, Gaveta A, saldo 10), selecionar a peça, registrar saída de 7, conferir saldo 3 e a mensagem textual de reposição. Tente retirar 4 adicionais para confirmar a rejeição e verifique que o saldo permaneceu em 3. Use Tab e Enter para verificar o caminho pelo teclado.

## Testes

`python -m unittest -v`

Os testes usam bancos temporários e não comprovam, por si só, validação com a usuária. O histórico grava horário UTC. Para backup, feche o aplicativo e copie o banco local para um local restrito.

