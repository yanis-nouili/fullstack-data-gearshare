from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.item import Item
from app.models.message import Message
from app.models.user import User
from app.repositories.conversation import ConversationRepository


def _conversation(db: Session, item: Item, initiateur: User) -> Conversation:
    conversation = Conversation(item_id=item.id, initiateur_id=initiateur.id)
    db.add(conversation)
    db.flush()
    return conversation


def test_get_by_item_et_initiateur_trouve_la_conversation_existante(
    db: Session, item_velo: Item, bob: User
) -> None:
    conversation = _conversation(db, item_velo, bob)

    resultat = ConversationRepository(db).get_by_item_and_initiateur(item_velo.id, bob.id)

    assert resultat is not None
    assert resultat.id == conversation.id


def test_get_by_item_et_initiateur_renvoie_none_si_absente(
    db: Session, item_velo: Item, bob: User
) -> None:
    resultat = ConversationRepository(db).get_by_item_and_initiateur(item_velo.id, bob.id)

    assert resultat is None


def test_add_persiste_la_conversation(db: Session, item_velo: Item, bob: User) -> None:
    conversation = Conversation(item_id=item_velo.id, initiateur_id=bob.id)

    resultat = ConversationRepository(db).add(conversation)

    assert resultat.id is not None


def test_add_message_persiste_le_message(db: Session, item_velo: Item, bob: User) -> None:
    conversation = _conversation(db, item_velo, bob)
    message = Message(conversation_id=conversation.id, auteur_id=bob.id, contenu="Bonjour")

    resultat = ConversationRepository(db).add_message(message)

    assert resultat.id is not None
    assert resultat.contenu == "Bonjour"


def test_list_for_user_inclut_mes_conversations_comme_initiateur(
    db: Session, item_velo: Item, bob: User
) -> None:
    conversation = _conversation(db, item_velo, bob)

    resultat = ConversationRepository(db).list_for_user(bob.id)

    assert [c.id for c in resultat] == [conversation.id]


def test_list_for_user_inclut_mes_conversations_comme_proprietaire(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    conversation = _conversation(db, item_velo, bob)

    resultat = ConversationRepository(db).list_for_user(alice.id)

    assert [c.id for c in resultat] == [conversation.id]


def test_list_for_user_exclut_les_conversations_ou_je_ne_suis_ni_l_un_ni_l_autre(
    db: Session, item_velo: Item, bob: User, carol: User
) -> None:
    _conversation(db, item_velo, bob)

    resultat = ConversationRepository(db).list_for_user(carol.id)

    assert resultat == []


def test_list_messages_tries_par_date_ascendante(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    # PostgreSQL fige now() pour toute la duree d'une transaction (fixture de test = une
    # seule transaction non commitee) : les deux messages auraient le meme created_at avec
    # server_default=func.now(), et l'ordre physique (= ordre d'insertion) ferait passer ce
    # test "par hasard" meme sans ORDER BY. On fixe donc des timestamps explicites, et on
    # insere en PREMIER celui dont le timestamp est le PLUS TARDIF (id le plus petit).
    conversation = _conversation(db, item_velo, bob)
    maintenant = datetime.now(timezone.utc)
    plus_tard = Message(
        conversation_id=conversation.id, auteur_id=alice.id, contenu="Salut",
        created_at=maintenant + timedelta(minutes=5),
    )
    db.add(plus_tard)
    db.flush()
    plus_tot = Message(
        conversation_id=conversation.id, auteur_id=bob.id, contenu="Bonjour",
        created_at=maintenant,
    )
    db.add(plus_tot)
    db.flush()

    resultat = ConversationRepository(db).list_messages(conversation.id)

    assert [m.id for m in resultat] == [plus_tot.id, plus_tard.id]


def test_compter_messages_depuis_exclut_mes_propres_messages(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    conversation = _conversation(db, item_velo, bob)
    db.add(Message(conversation_id=conversation.id, auteur_id=bob.id, contenu="Bonjour"))
    db.flush()

    assert ConversationRepository(db).compter_messages_depuis(
        conversation.id, depuis=None, exclure_auteur_id=bob.id
    ) == 0
    assert ConversationRepository(db).compter_messages_depuis(
        conversation.id, depuis=None, exclure_auteur_id=alice.id
    ) == 1


def test_compter_messages_depuis_ignore_les_messages_anterieurs(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    conversation = _conversation(db, item_velo, bob)
    coupure = datetime.now(timezone.utc)
    db.add(Message(
        conversation_id=conversation.id, auteur_id=bob.id, contenu="Avant",
        created_at=coupure - timedelta(minutes=5),
    ))
    db.add(Message(
        conversation_id=conversation.id, auteur_id=bob.id, contenu="Apres",
        created_at=coupure + timedelta(minutes=5),
    ))
    db.flush()

    assert ConversationRepository(db).compter_messages_depuis(
        conversation.id, depuis=coupure, exclure_auteur_id=alice.id
    ) == 1


def test_toucher_lecture_initiateur_met_a_jour_la_bonne_colonne(
    db: Session, item_velo: Item, bob: User
) -> None:
    conversation = _conversation(db, item_velo, bob)

    ConversationRepository(db).toucher_lecture(conversation, est_initiateur=True)

    assert conversation.lu_initiateur_at is not None
    assert conversation.lu_proprietaire_at is None


def test_toucher_lecture_proprietaire_met_a_jour_la_bonne_colonne(
    db: Session, item_velo: Item, bob: User
) -> None:
    conversation = _conversation(db, item_velo, bob)

    ConversationRepository(db).toucher_lecture(conversation, est_initiateur=False)

    assert conversation.lu_proprietaire_at is not None
    assert conversation.lu_initiateur_at is None


def test_list_for_user_trie_par_dernier_message_pas_par_creation(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    # Conversation.created_at explicitement CONTRADICTOIRE avec l'ordre attendu : si le
    # tri se basait par erreur sur Conversation.created_at, B sortirait avant A (B est plus
    # "recente" a la creation). Mais A a recu un message bien plus tard : le bon tri (par
    # dernier message) doit donc renvoyer [A, B], l'oppose de ce que donnerait le mutant.
    deuxieme_item = Item(titre="Perceuse", tarif_jour=2, disponible=True, owner_id=alice.id)
    db.add(deuxieme_item)
    db.flush()

    t0 = datetime.now(timezone.utc)

    conversation_a = Conversation(item_id=item_velo.id, initiateur_id=bob.id, created_at=t0)
    db.add(conversation_a)
    db.flush()
    db.add(Message(
        conversation_id=conversation_a.id, auteur_id=bob.id, contenu="Premier", created_at=t0,
    ))
    db.flush()

    conversation_b = Conversation(
        item_id=deuxieme_item.id, initiateur_id=bob.id, created_at=t0 + timedelta(minutes=10),
    )
    db.add(conversation_b)
    db.flush()
    db.add(Message(
        conversation_id=conversation_b.id, auteur_id=bob.id, contenu="Second",
        created_at=t0 + timedelta(minutes=10),
    ))
    db.flush()

    db.add(Message(
        conversation_id=conversation_a.id, auteur_id=bob.id, contenu="Relance",
        created_at=t0 + timedelta(hours=1),
    ))
    db.flush()

    resultat = ConversationRepository(db).list_for_user(bob.id)

    assert [c.id for c in resultat] == [conversation_a.id, conversation_b.id]
