# TabMWP sur le cluster de Télécom Paris

**Le Mac sert à écrire le code avec Codex. Le cluster conserve les données et exécute les calculs.** Pour un essai, on peut envoyer les fichiers enregistrés sur le Mac par SSH, y compris les modifications sans commit. GitHub sert au partage avec l'équipe et à la revue. Il n'y a pas besoin de cloner le dépôt sur le cluster pour cette méthode.

Pour les données seules, arrête-toi à l'étape 3. Tu peux demander la mise à disposition du modèle et du dataset à l'équipe du cluster dès maintenant, avant d'installer le VPN.

**Pour une équipe de trois**, privilégie une copie de TabMWP sur le cluster. Dans Git, partagez le [script de téléchargement](../scripts/download_tabmwp.py) et les tests. Les JSON et les poids restent hors du dépôt, conformément aux [règles du projet](../CLAUDE.md).

## Où stocker les données et où calculer ?

D'après la [documentation Storage de Télécom Paris](https://computing.telecom-paris.fr/docs/user-guide/storage/), le stockage NFS est visible depuis la passerelle et les nœuds de calcul. Chaque compte conserve ses propres droits sur les dossiers. Tous les jobs peuvent donc lire la même copie si le groupe y a accès.

| Besoin | Ressource |
|---|---|
| Utiliser une copie publique | `$PUBLIC_DATA/datasets` pour les jeux publics et `$HF_PUBLIC` pour les ressources Hugging Face. Seul le support y ajoute des fichiers. |
| Stocker le jeu de données commun | `/work/PROJECT/<projet>`, espace WORK de projet sur demande. |
| Conserver le code et de petits fichiers personnels | `$HOME`, sauvegardé chaque semaine. |
| Produire des sorties régénérables | SCRATCH sur demande. Les fichiers inutilisés pendant 30 jours sont supprimés. |
| Archiver les résultats terminés | STORE sur demande. WORK, SCRATCH et STORE ne sont pas sauvegardés. |

Changer de répertoire avec `cd` laisse le terminal sur le même nœud. Le lanceur soumet les jobs avec `sbatch`. Slurm attribue un nœud CPU pour `data`, `share` et `prepare`, puis un GPU pour `test 3090`. Chaque dossier sous `~/project4/runs/` contient le code d'un envoi. Les données restent à leur emplacement commun.

## 1. Se connecter depuis le Mac

1. **Sur le réseau de l'école**, essaie d'ouvrir la [documentation du cluster](https://computing.telecom-paris.fr/). Si elle s'ouvre, passe directement à SSH.
2. **Depuis chez toi**, ouvre [Éole → Connexions aux réseaux → Accès extérieur](https://eole.telecom-paris.fr/vos-services/services-numeriques/connexions-aux-reseaux#exterieur). Cette page est [accessible sans VPN](https://outils101.telecom-paris.fr/net_intro/). Connecte-toi avec ton compte Télécom si demandé.
3. Suis la procédure **macOS** d'Éole. Installe le client indiqué par l'école et importe le profil qu'elle fournit. Si elle propose un fichier `.ovpn` pour OpenVPN Connect, [ouvre-le dans l'application et confirme l'import](https://openvpn.net/connect-docs/import-profile/). Le certificat `.pem` seul ne constitue pas un profil. Conserve le profil hors du dépôt.
4. Active la connexion. La [DSI](https://doc.telecom-paris.fr/reseau/vpn.html) indique la passerelle `vpn.telecom-paris.fr`, en TCP sur le port 443, et les identifiants des postes de l'école. Vérifie que le site du cluster s'ouvre. En cas de problème de profil ou de certificat, passe par [l'assistance Télécom](https://sos.telecom-paris.fr/).

**Terminal du Mac** — remplace `mon_login` par ton identifiant court Télécom. Répète la commande `export` à chaque nouveau terminal. Ne mets aucun mot de passe dans la commande ou dans le projet.

```bash
export TP_LOGIN=mon_login
ssh "$TP_LOGIN@gpu-gw.enst.fr"
```

À la première connexion, compare l'empreinte SSH avec celle fournie par l'école ou confirmée par le support avant d'accepter. La saisie du mot de passe reste invisible. D'après le courriel de bienvenue, la première connexion crée le compte cluster.

## 2. Vérifier les accès avant de réserver un GPU

**Terminal après connexion SSH** — la passerelle `gpu-gw` sert à inspecter les fichiers et à soumettre les calculs à Slurm. Lance les installations lourdes, les téléchargements et le modèle sur les nœuds de calcul. Ferme la session après les vérifications avec `exit`. Si un écran affiche `lines 1-…` ou `(END)`, la touche `q` ramène à l'invite.

```bash
hostname
whoami
sinfo -s
myquota
module avail python 2>&1 | cat
if [ -n "$PUBLIC_DATA" ]; then
    ls "$PUBLIC_DATA/datasets"
fi
printf 'HF_PUBLIC=%s\n' "$HF_PUBLIC"
if [ -n "$HF_PUBLIC" ]; then
    grep -Ei 'tabmwp|promptpg|tablegpt' "$HF_PUBLIC/INDEX.md"
    ls "$HF_PUBLIC/datasets"
fi
```

- Note le nom **exact** des partitions CPU et RTX 3090 dans `sinfo`. L'astérisque désigne la partition par défaut et ne fait pas partie du nom. Le courriel indique un maximum de **4 jobs simultanés** et **36 h par job**. Un premier essai demande un seul GPU quelques minutes.
- Si `HF_PUBLIC` est vide, vérifie avec le support que l'espace partagé est activé pour ton compte. Si le modèle est présent, cherche notamment `config.json`, les fichiers du tokenizer et les poids `.safetensors`.
- L'espace est en lecture seule. Passe le chemin complet à `from_pretrained` pour le tokenizer et le modèle. Garde `HF_HOME` et `HF_HUB_CACHE` dans un espace personnel accessible en écriture. Ne copie aucun poids dans ton dépôt.
- Le jeu retenu est [TabMWP dans PromptPG](https://github.com/lupantech/PromptPG/tree/main/data/tabmwp). C'est une source GitHub. Si une copie existe déjà, vérifie son origine et ses découpages avant de la réutiliser. `lupantech/PromptPG` est le nom du dépôt GitHub, pas un identifiant de dataset Hugging Face vérifié.

**Demande au support** — si la copie publique manque, la [procédure de demande d'espace](https://computing.telecom-paris.fr/docs/user-guide/storage/#request-a-space) prévoit un espace WORK de projet. Le support confirme l'attribution, le chemin et le quota. Remplace les champs entre crochets. Le volume de 1 Go est une estimation pour les quatre JSON (environ 43 Mo), les variantes et de petits résultats, hors poids du modèle.

> **Objet — Storage request – WORK projet TabMWP**
>
> Bonjour,
>
> Pour notre projet étudiant de raisonnement sur tableaux, pourrions-nous obtenir un espace WORK commun aux trois comptes suivants ?
>
> - Identifiant du demandeur — [login Télécom]
> - Projet — Project4 TabMWP
> - Membres — [login 1], [login 2], [login 3]
> - Usage — une copie des JSON officiels de [TabMWP](https://github.com/lupantech/PromptPG/tree/main/data/tabmwp), leurs variantes et nos résultats de validation
> - Volume estimé — 1 Go
> - Date de fin — [date de fin du projet]
>
> Si TabMWP existe déjà dans le catalogue public, pourriez-vous nous indiquer son chemin ? Pourriez-vous également ajouter le modèle `tablegpt/TableGPT2-7B` à l'espace Hugging Face partagé s'il est absent ?
>
> Merci beaucoup !

Reviens sur le Mac avec `exit`.

## 3. Obtenir TabMWP sur le cluster

**Sur le Mac**, ouvre un terminal à la racine de Project4. Le script [telecom.sh](../cluster/telecom.sh) appelle SSH et Slurm pour toi. Il utilise `TP_LOGIN` défini à l'étape 1. La commande suivante vérifie les partitions, Python et le modèle. Vérifie aussi le catalogue général `$PUBLIC_DATA/datasets` et les quotas comme à l'étape 2.

```bash
bash cluster/telecom.sh check
```

La vérification sur la passerelle a confirmé les noms `CPU`, `3090` et `P100`, le module `python/3.11.13` et le répertoire partagé `$HF_PUBLIC`. Utilise `myquota` sur la passerelle pour vérifier ton quota. Si la partition CPU change, fais `export TP_CPU_PARTITION=nom_exact` sur le Mac.

La commande `check` indique le chemin du modèle disponible. Si elle affiche `TableGPT2-7B missing or incomplete`, tu peux quand même lancer la préparation sur CPU. Demande le modèle au support avant le test GPU.

**Choisis un seul des trois cas.**

| Espace | Qui peut y déposer les données ? | Action |
|---|---|---|
| `$PUBLIC_DATA/datasets` ou `$HF_PUBLIC/datasets` | L'équipe du cluster | Demande la copie officielle et son chemin, puis utilise le cas A. |
| Dossier de projet attribué au groupe | La personne de l'équipe étudiante ayant le droit d'écriture | Une seule personne effectue le cas B. |
| `~/project4/tabmwp` sur le cluster | Toi | Le cas C permet de démarrer en attendant l'accès partagé. |

### A. La copie commune existe déjà

Demande le chemin exact contenant directement `problems_train.json`, `problems_dev.json`, `problems_test.json` et `splits.json`. Un jeu Hugging Face en Parquet nécessite une autre méthode de lecture.

**Sur le cluster, après connexion SSH**, chaque membre de l'équipe crée son propre raccourci. Remplace la valeur de `SOURCE` par le vrai chemin. Aucun fichier ne sera copié.

```bash
SOURCE=/chemin/communique/vers/tabmwp
mkdir -p "$HOME/project4"
test -r "$SOURCE/problems_dev.json" && ln -sT "$SOURCE" "$HOME/project4/tabmwp"
ls -ld "$HOME/project4/tabmwp"
exit
```

Si la destination existe, `ln` la laisse intacte. Examine-la avec `ls -ld`. Pour conserver une copie privée avant de passer au partage, renomme-la uniquement si aucun job ne l'utilise et que le nouveau nom est libre. Ne supprime rien dans le répertoire partagé.

**Sur le Mac**, lance `bash cluster/telecom.sh data`. Quand le raccourci existe, le job vérifie uniquement les quatre fichiers. Il ne tente aucune écriture dans la source.

### B. Le support a attribué un dossier de projet en écriture

**Sur le cluster**, vérifie d'abord le chemin fourni par l'école. Le répertoire parent doit déjà exister. Le groupe propriétaire doit correspondre à celui de ton projet et les trois membres doivent pouvoir y accéder. Si les droits reposent sur des ACL particulières, demande au support comment effectuer le dépôt.

```bash
id -nG
ls -ld /chemin/du/projet
test -w /chemin/du/projet && echo "Écriture autorisée"
exit
```

**Sur le Mac**, une seule personne lance la commande suivante avec le chemin absolu du dossier parent **sur le cluster**. Le chemin montré est un exemple à remplacer. Le lanceur accepte les chemins sans espaces.

```bash
bash cluster/telecom.sh share /chemin/du/projet
```

Le job CPU crée le sous-dossier `tabmwp` avec lecture et accès pour le groupe. Les nouveaux fichiers sont lisibles par ce groupe. Le script refuse les destinations sous `$HF_PUBLIC`. Attends `Shared data OK` dans le journal puis communique le chemin affiché après `Data directory`. Chaque membre, y compris toi, suit ensuite le cas A. Fais confirmer par un coéquipier que sa vérification réussit.

### C. Tu n'as pas de chemin de groupe

**Sur le Mac**, pour un premier essai sans attendre, une seule personne peut lancer la commande suivante. Elle télécharge les fichiers uniquement sur le cluster, dans son espace personnel si aucun raccourci n'a été créé. Les autres comptes attendent la copie commune ou peuvent faire de même s'ils doivent travailler immédiatement.

```bash
bash cluster/telecom.sh data
```

Ce job demande un CPU et aucun GPU. Il n'installe ni PyTorch ni le modèle. Les quatre JSON représentent environ 43 Mo. [Le script](../scripts/download_tabmwp.py) vérifie les empreintes Git de la [version de PromptPG retenue](https://github.com/lupantech/PromptPG/tree/5a1a52214521590b075f545b76a4f5ce666345e3/data/tabmwp). Il réutilise les fichiers conformes, signale les différences sans écraser et ignore les images et les sous-ensembles 1k.

### Suivre chaque job depuis le Mac

Une soumission réussie affiche `Submitted batch job 12345`. Remplace `12345` par le numéro réellement reçu à chaque soumission.

```bash
bash cluster/telecom.sh status
bash cluster/telecom.sh log 12345
```

`PD` indique l'attente, `R` l'exécution. Le journal peut être absent tant que le job attend. Après sa disparition de la file, lis le journal. Cherche quatre lignes `Verified` puis `Data OK` ou `Shared data OK`. Une demande acceptée par [Slurm](https://slurm.schedmd.com/sbatch.html) ne garantit pas la réussite du calcul. Tu peux fermer le terminal après la soumission et te reconnecter plus tard.

## 4. Préparer Python sur le cluster

**Sur le Mac**, une fois par personne, une fois la source de données choisie et le premier job terminé.

```bash
bash cluster/telecom.sh prepare
```

Attends `Preparation OK` dans le journal du nouveau job. Celui-ci vérifie les données, puis installe l'environnement dans `~/envs/project4-cu126` sur le cluster. L'environnement et la copie privée éventuelle comptent dans le quota personnel. La copie du modèle sous `$HF_PUBLIC` est commune.

Le [job Slurm](../cluster/job.sh) charge Python 3.11.13 et utilise [PyTorch 2.9.1 avec CUDA 12.6](https://pytorch.org/get-started/previous-versions/#v291) ainsi que les [versions des bibliothèques](../cluster/requirements.txt) fixées pour ce test. Les paquets PyTorch incluent le runtime CUDA. Aucun module CUDA supplémentaire n'est requis pour cette installation sans compilation. Ce choix reste à valider sur une machine de l'école.

## 5. Essayer une question de validation

**Sur le Mac**, si le nom affiché par `sinfo` est exactement `3090`, lance la commande ci-dessous. Sinon, remplace `3090` par le nom exact de la partition RTX 3090.

```bash
bash cluster/telecom.sh test 3090
```

Le job demande un GPU pendant 15 minutes au maximum. Le lanceur cherche d'abord `$HF_PUBLIC/models/tablegpt/TableGPT2-7B`, puis la version `main` déjà présente dans ton [cache Hugging Face](https://huggingface.co/docs/huggingface_hub/en/guides/manage-cache) du cluster. Il vérifie la présence des [quatre fichiers de poids](https://huggingface.co/tablegpt/TableGPT2-7B/tree/main), de leur index et des fichiers de configuration et de tokenisation. Si aucun chemin ne convient, il s'arrête avant la soumission GPU. Aucun poids n'est téléchargé. Note le chemin affiché et utilise la même révision pour toutes les comparaisons.

- **Premier choix** — RTX 3090, avec BF16 natif. La P100 est une solution de repli avec FP16. Le script teste une opération CUDA, puis vérifie la prise en charge native de BF16. Garde le même GPU et la même précision pour comparer les stratégies.
- **Test** — [TableGPT2-7B](https://huggingface.co/tablegpt/TableGPT2-7B) en [4 bits](https://huggingface.co/docs/bitsandbytes/en/installation), une question fixe de validation, aucune démonstration. La table complète, le titre, la question, l'unité et les choix éventuels composent le message. Les réponses et solutions de référence restent séparées.
- **Succès technique** — le journal contient `CUDA test: 2.0`, une ligne `Prediction:` et `Inference OK`. Cela confirme la génération d'une réponse. La justesse reste à évaluer. Conserve le numéro du job, son dossier et son journal pour le [suivi des expériences](../experiments/README.md).

## 6. Modifier ici, relancer là-bas

Enregistre tes modifications sur le Mac. Relance uniquement `bash cluster/telecom.sh test 3090` avec la bonne partition. Si les dépendances ont changé, relance d'abord `prepare`. Évite de modifier l'environnement pendant un job en cours.

Chaque envoi crée un dossier privé distinct sous `~/project4/runs/` et un journal dans `~/project4/logs/` sur le cluster. Le dossier contient les versions de paquets dans `environment.txt` après installation ou inférence. Les empreintes du code figurent dans le journal. La liste d'envoi est limitée aux cinq fichiers suivants.

- `cluster/check.sh`, `cluster/job.sh` et `cluster/requirements.txt`
- `scripts/download_tabmwp.py` et `scripts/smoke_tablegpt.py`

Si tu ajoutes un module Python nécessaire au test, ajoute aussi son chemin à la commande `tar` du lanceur. La liste exclut le dépôt Git, les secrets, les documents et les données. Pour préparer une expérience publiée, conserve un commit reproductible et suis les [règles de l'équipe](../CLAUDE.md).

Pour ouvrir un journal de test dans Codex après le lancement, enregistre-le sur le Mac dans le dossier ignoré par Git. Vérifie son contenu avant de le partager.

```bash
mkdir -p outputs
bash cluster/telecom.sh log 12345 > outputs/job-12345.log
```

## Dépannage

| Symptôme | Vérification |
|---|---|
| SSH expire | Vérifie le réseau de l'école ou le VPN, puis essaie le site du cluster. |
| `Permission denied` | Vérifie l'identifiant court, puis les droits sur le répertoire demandé. |
| `Invalid partition name` | Relis `sinfo -s` et vérifie aussi les partitions autorisées pour ton compte. |
| `does not match PromptPG` | Vérifie la provenance et le format du fichier. Ne modifie pas la copie de l'équipe. |
| `No space left` ou quota atteint | Consulte le [stockage](https://computing.telecom-paris.fr/docs/user-guide/storage/) avant de créer une autre installation. |
| `no kernel image` | Vérifie le GPU et la version de PyTorch dans le journal, surtout sur P100. |
| Un job a disparu | Sur le cluster, utilise `sacct -j 12345 --format=JobID,State,ExitCode,Elapsed`. Pour annuler ton propre job, vérifie son numéro avant `scancel 12345`. |

Les consignes d'accès et les limites sont celles communiquées par l'école. Depuis le VPN, consulte aussi les pages [modules](https://computing.telecom-paris.fr/docs/software/modules/), [Python](https://computing.telecom-paris.fr/docs/software/list/python/), [CUDA](https://computing.telecom-paris.fr/docs/software/list/cuda/) et [JupyterHub](https://computing.telecom-paris.fr/docs/software/jupyterhub/access/). JupyterHub reste une option pour explorer les données sur CPU.
