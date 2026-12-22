# GitHub Autonomous Maintainer

Prototype pour **yurri775**. Une GitHub Action audite un dépôt public
autorisé par cycle, construit une proposition lorsqu'une règle revue
s'applique et produit un rapport HTML, un état JSON et un patch. Le premier
pilote propose une procédure PowerShell dans le README de **guardloop**.

## Vérifier localement

```bash
python3 -m unittest discover -s tests -v
python3 maintainer.py --repository yurri775/guardloop --output out --discover
```

Le dry-run ne nécessite aucun jeton ni modèle. La découverte recense d'autres
dépôts publics sans les ajouter au registre. Le patch est vérifié dans un
répertoire temporaire, sans exécuter le code cible. Le rapport distingue ces
contrôles des tests applicatifs éventuels.

## Exécuter sur GitHub

1. Utiliser le dépôt public `yurri775/github-autonomous-maintaine`. Publier les
   fichiers sur une branche dédiée et les intégrer après revue humaine.
2. Dans **Actions**, lancer **Portfolio dry-run** sur la branche par défaut et
   choisir `yurri775/guardloop`. Vérifier l'artefact `maintainer-audit`.
3. Pour la faisabilité IA, choisir un digest du dépôt officiel
   `ollama/ollama`, renseigner `OLLAMA_IMAGE=ollama/ollama@sha256:…` dans
   **Settings → Secrets and variables → Actions → Variables**, puis lancer
   **CPU model feasibility**. Examiner `probe.json` et les logs de ressources.
4. Après validation, définir `MAINTAINER_SCHEDULE=enabled`. La planification
   est `17 */6 * * *` en UTC. Pour quatre heures, modifier le cron en
   `17 */4 * * *` dans une PR et régler `MAINTAINER_HOURS=4`.

Le workflow de planification est en lecture seule. La date affichée est
théorique. GitHub peut retarder une exécution et désactive la planification
des dépôts publics après 60 jours sans activité.
[Planification GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

## Préparer une PR dans guardloop

`templates/guardloop-publish.yml` est le workflow pilote à installer **par
une PR humaine dans guardloop**. Remplacer les deux occurrences de
`AUDITED_MAINTAINER_COMMIT` par le SHA complet révisé du dépôt central.
Dans guardloop, autoriser **Settings → Actions → General → Allow GitHub Actions
to create and approve pull requests** si la politique du compte le permet.
Le workflow demande uniquement les permissions `contents: write` et
`pull-requests: write` dans le job de publication. Il n'appelle aucune
opération d'approbation ou de fusion.

Après intégration humaine, **Publish guarded maintenance proposal**
s'exécute toutes les six heures à la minute 47 UTC. Il peut aussi être lancé
manuellement depuis la branche par défaut. Il crée au plus une branche
`maintainer/guardloop-powershell` et ouvre une PR brouillon. Une branche déjà
présente provoque une sortie sans écriture, y compris si un essai précédent
a été interrompu.
Examiner cette branche avant de la supprimer ou de reprendre la PR à la main.
Les checks d'une PR produite par le jeton natif peuvent nécessiter une
approbation humaine.
[Périmètre et événements du jeton natif](https://docs.github.com/en/actions/concepts/security/github_token).

## Coût et état

Le calcul utilise les runners Linux standard des dépôts publics. GitHub
indique que leur utilisation est gratuite et publie 4 vCPU et 16 Go de RAM
pour ce type de runner. Les artefacts sont distincts du calcul. Ici les
rapports sont petits et conservés sept jours. Vérifier la consommation et les
limites de stockage du compte avant activation. Le code exclut les dépôts
privés et les workflows ne requièrent aucun fournisseur IA payant.
[Runners](https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/choose-the-runner-for-a-job) ·
[Facturation et stockage](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

La rotation utilise le créneau UTC, l'état récent est repris depuis le
dernier artefact disponible et les PR ouvertes font office de garde-fou
durable. Sans artefact encore disponible, l'état repart à zéro. Un quota
GitHub ou trois erreurs successives suspendent les audits. Après avoir
résolu la cause, lancer manuellement le workflow avec **resume**.
Pour l'arrêt administratif, retirer `MAINTAINER_SCHEDULE` ou désactiver
le workflow dans **Actions**. L'historique des exécutions reste visible.

## État du périmètre

La découverte et l'audit structurel couvrent le registre. La première règle
de patch et le workflow de publication ciblent guardloop. Le modèle a un
workflow de faisabilité distinct. Les décisions de publication suivent la
règle déterministe revue. Les audits métier complets, la génération de code
par LLM, le lancement isolé des suites des dépôts et le déploiement GitHub
Pages ne font pas partie de cette version. Le rapport HTML peut être ouvert
depuis l'artefact et ne requiert aucun serveur.
