<!--
SPDX-FileCopyrightText: 2026 bobyone
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Politique de confidentialité (projet)

> Projet à faire valider par un professionnel du droit ; ne constitue pas un
> conseil juridique. Version 1.2 du 30 novembre 2026. **Cette version
> française fait foi** ; les autres langues en sont des traductions. Elle sera
> accessible depuis l'interface de la MCP App.
>
> Il n'y a pas de conditions générales d'utilisation : l'usage du logiciel est
> régi par sa licence, `GPL-2.0-or-later`.

## Qui traite vos données

`gandi-mcp` est un logiciel libre qui s'exécute sur votre propre ordinateur.
Ses auteurs ne collectent, ne reçoivent et ne conservent aucune de vos
données. Lorsque vous l'utilisez, vous (ou votre organisation) restez
responsable des données que vous traitez avec lui.

## Ce que le logiciel traite

- **Modèles de configuration**. Les réglages peuvent contenir des
  identifiants de boîte mail ou des données personnelles dans les valeurs
  DNS et les redirections web. L’application ou la page locale privée
  conserve ces réglages en mémoire et les transmet à Gandi. Le modèle d’IA
  reçoit des métadonnées limitées et les états des applications.
- **Vos Personal Access Tokens Gandi** : conservés dans le trousseau de votre
  système d'exploitation, envoyés uniquement à l'API Gandi, jamais montrés au
  modèle d'IA. Vous les saisissez dans l'application ou sur une page
  temporaire de votre propre ordinateur, jamais dans la conversation.
- **Les jetons renouvelés** : après votre confirmation, le logiciel vérifie
  auprès de Gandi que les deux jetons sont associés au même utilisateur,
  puis met à jour le trousseau. Le modèle reçoit la date d'expiration.
- **Les résultats de facturation et d'organisation** : le modèle peut voir
  les soldes et les tarifs, l'identifiant de partage, le nom d'utilisateur
  et la langue, ainsi que les identifiants, les noms, les types, le pays et
  les indicateurs des organisations ou clients. Le logiciel ne conserve
  pas ces résultats. Pour une écriture, la page locale privée affiche les
  coordonnées sélectionnées et transmet vos modifications à Gandi après
  confirmation. Le logiciel garde ces coordonnées en mémoire le temps de
  l’opération et les masque au modèle.
- **Les réglages de vos comptes** (le nom que vous donnez à chaque compte, son
  environnement, son éventuelle lecture seule, le compte par défaut) :
  conservés dans un fichier de préférences sur votre ordinateur, sans aucun
  secret, et transmis au modèle d'IA lorsqu'il liste vos comptes.
- **L'identité Gandi associée à un jeton** (nom d'utilisateur et nom complet) :
  lue auprès de Gandi lorsque vous enregistrez un jeton, affichée pour vous,
  jamais conservée.
- **Les coordonnées des contacts que vous donnez** pour enregistrer,
  transférer ou modifier un domaine (nom, adresse, e-mail, téléphone) : vous
  les donnez dans la conversation, donc au modèle d'IA, ou dans l'écran
  « Domaines » de l'application, d'où elles ne vont pas au modèle ; le
  logiciel les envoie à Gandi. Dans les réponses de Gandi, les coordonnées des
  contacts ne sont montrées au modèle que si vous les demandez ; l'application
  vous les affiche en entier, à vous seul.
- **Les codes d'autorisation de transfert** : vous les saisissez sur une page
  temporaire de votre ordinateur, jamais dans la conversation ; ils restent en
  mémoire jusqu'à l'opération et ne sont envoyés qu'à Gandi.
- **Vos commandes** (enregistrement, renouvellement, restauration, transfert
  de domaines) : leur prix vous est montré et vous les confirmez hors du
  modèle ; elles sont payées par l'organisation Gandi que vous choisissez.
- **Vos données Gandi** (domaines et leurs contacts, enregistrements DNS,
  boîtes mail, certificats, hébergements, factures) : lues auprès de Gandi
  lorsqu'un outil en a besoin, conservées en mémoire uniquement, jamais
  écrites sur disque par le logiciel, sauf si vous demandez un export. Les
  enregistrements DNS peuvent contenir des données personnelles (une adresse
  e-mail dans un enregistrement TXT) ; les valeurs longues ne sont pas
  transmises au modèle.
- **Les fichiers que vous exportez** (fichiers de zone, exemples de
  configuration des clés TSIG) : écrits, à votre demande, dans le répertoire
  de travail du logiciel sur votre ordinateur, et conservés jusqu'à ce que vous
  les supprimiez. Le modèle n'apprend que leur nom, leur taille et leur nombre
  d'enregistrements. Un exemple de configuration contient le secret de sa clé :
  son fichier n'est lisible que par vous, et ce secret n'est jamais montré au
  modèle.
- **Votre messagerie** (adresses de vos boîtes mail et de leurs alias,
  redirections de messagerie et leurs destinations, messages des répondeurs
  automatiques) : lue auprès de Gandi lorsqu'un outil en a besoin, jamais
  conservée, et **jamais transmise au modèle d'IA**. Le modèle voit une
  référence opaque à la place de chaque adresse ; les adresses ne sont
  affichées qu'à vous, sur les pages de confirmation et dans l'application.
  Quand vous modifiez votre messagerie, ce qui est personnel (l'adresse d'une
  nouvelle boîte mail, son mot de passe, les alias, les destinations, le
  message d'un répondeur) est saisi par vous sur une page locale ou dans
  l'application, transmis à Gandi seulement, et jamais conservé ; le mot de
  passe d'une boîte mail n'est jamais réaffiché. Une clé aléatoire, qui ne
  contient aucune adresse, est conservée dans votre trousseau pour calculer
  ces références.
- **Les fichiers de zone que vous importez** : lus dans le répertoire de
  travail et envoyés à Gandi seulement, pour remplacer les enregistrements de
  la zone ; le modèle n'apprend que leur nom, leur taille et leur nombre
  d'enregistrements.
- **Vos certificats** : les noms qu'ils couvrent, leur statut et leurs dates
  sont montrés au modèle d'IA ; les coordonnées qui leur sont rattachées (nom,
  e-mail, téléphone, organisation) ne sont **jamais transmises au modèle**. Les
  demandes de signature de certificat (CSR) que vous utilisez sont lues dans le
  répertoire de travail et envoyées à Gandi seulement ; vos clés privées ne
  sont jamais lues. Les certificats que vous téléchargez sont écrits dans le
  répertoire de travail et conservés jusqu'à ce que vous les supprimiez ; le
  modèle n'apprend que le nom de leurs fichiers.

- **Vos ressources Web Hosting** : l'assistant reçoit les identifiants, les
  noms et les états des instances, les noms de domaine des hôtes virtuels et
  leurs métadonnées HTTPS. Le logiciel filtre les informations de connexion
  et les paramètres des applications. Pour créer ou supprimer un hôte
  virtuel ou purger son cache, il transmet à Gandi l’identifiant de
  l’instance et le nom de domaine. Pour modifier la stratégie HTTPS,
  il transmet également la stratégie que vous confirmez. Il traite ces
  données en mémoire le temps de la demande ou de la confirmation.

## Qui les reçoit

- **Gandi**, pour effectuer les opérations que vous demandez.
- **Le fournisseur de votre assistant d'IA** (par exemple Anthropic ou
  OpenAI) : les résultats des outils sont transmis au modèle que vous
  utilisez, sans vos adresses de messagerie. Leur traitement relève de la politique de confidentialité de ce
  fournisseur et des réglages de votre client.

## Vos droits

Le logiciel ne conserve aucune copie de vos données Gandi, sauf les fichiers
que vous exportez dans son répertoire de travail, que vous pouvez supprimer à
tout moment. Pour supprimer un
jeton et les réglages de son compte, supprimez le compte dans le logiciel : il
efface les deux.
Exercez vos droits sur les données détenues par Gandi ou par votre
fournisseur d'IA directement auprès d'eux.

## Contact

Pour toute question sur cette politique : ouvrez une issue sur
<https://github.com/bobyone/gandi-mcp/issues>.
