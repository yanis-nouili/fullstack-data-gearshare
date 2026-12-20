import pytest
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse, RessourceIntrouvable
from app.models.item import Item
from app.models.user import User
from app.repositories.conversation import ConversationRepository
from app.repositories.item import ItemRepository
from app.services.messagerie import MessagerieService


def _service(db: Session) -> MessagerieService:
    return MessagerieService(ConversationRepository(db), ItemRepository(db))


def test_envoyer_message_cree_la_conversation_au_premier_message(
    db: Session, item_velo: Item, bob: User
) -> None:
    message = _service(db).envoyer_message(item_id=item_velo.id, auteur_id=bob.id, contenu="Bonjour")

    assert message.contenu == "Bonjour"
    conversation = ConversationRepository(db).get_by_item_and_initiateur(item_velo.id, bob.id)
    assert conversation is not None
    assert message.conversation_id == conversation.id


def test_envoyer_message_reutilise_la_conversation_existante(
    db: Session, item_velo: Item, bob: User
) -> None:
    service = _service(db)
    premier = service.envoyer_message(item_id=item_velo.id, auteur_id=bob.id, contenu="Bonjour")
    second = service.envoyer_message(item_id=item_velo.id, auteur_id=bob.id, contenu="Toujours dispo ?")

    assert premier.conversation_id == second.conversation_id


def test_envoyer_message_sur_son_propre_item_leve_acces_refuse(
    db: Session, item_velo: Item, alice: User
) -> None:
    with pytest.raises(AccesRefuse):
        _service(db).envoyer_message(item_id=item_velo.id, auteur_id=alice.id, contenu="Bonjour")


def test_envoyer_message_item_inexistant_leve_ressource_introuvable(db: Session, bob: User) -> None:
    with pytest.raises(RessourceIntrouvable):
        _service(db).envoyer_message(item_id=999999, auteur_id=bob.id, contenu="Bonjour")


def test_repondre_ajoute_un_message_a_la_conversation(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    service = _service(db)
    premier = service.envoyer_message(item_id=item_velo.id, auteur_id=bob.id, contenu="Bonjour")

    reponse = service.repondre(
        conversation_id=premier.conversation_id, auteur_id=alice.id, contenu="Salut"
    )

    assert reponse.conversation_id == premier.conversation_id
    assert reponse.auteur_id == alice.id


def test_repondre_tiers_sans_lien_leve_acces_refuse(
    db: Session, item_velo: Item, bob: User, carol: User
) -> None:
    service = _service(db)
    message = service.envoyer_message(item_id=item_velo.id, auteur_id=bob.id, contenu="Bonjour")

    with pytest.raises(AccesRefuse):
        service.repondre(conversation_id=message.conversation_id, auteur_id=carol.id, contenu="?")


def test_repondre_conversation_absente_leve_ressource_introuvable(db: Session, bob: User) -> None:
    with pytest.raises(RessourceIntrouvable):
        _service(db).repondre(conversation_id=999999, auteur_id=bob.id, contenu="Bonjour")


def test_mes_conversations_isole_les_utilisateurs_sans_lien(
    db: Session, item_velo: Item, bob: User, carol: User
) -> None:
    service = _service(db)
    service.envoyer_message(item_id=item_velo.id, auteur_id=bob.id, contenu="Bonjour")

    assert service.mes_conversations(user_id=carol.id) == []


def test_messages_de_tiers_sans_lien_leve_acces_refuse(
    db: Session, item_velo: Item, bob: User, carol: User
) -> None:
    service = _service(db)
    message = service.envoyer_message(item_id=item_velo.id, auteur_id=bob.id, contenu="Bonjour")

    with pytest.raises(AccesRefuse):
        service.messages_de(conversation_id=message.conversation_id, user_id=carol.id)


def test_mes_conversations_compte_les_messages_non_lus_de_l_autre(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    service = _service(db)
    service.envoyer_message(item_id=item_velo.id, auteur_id=bob.id, contenu="Bonjour")

    conversations = service.mes_conversations(user_id=alice.id)

    assert conversations[0].non_lus == 1
    assert service.mes_conversations(user_id=bob.id)[0].non_lus == 0


def test_messages_de_marque_la_conversation_comme_lue(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    service = _service(db)
    message = service.envoyer_message(item_id=item_velo.id, auteur_id=bob.id, contenu="Bonjour")

    service.messages_de(conversation_id=message.conversation_id, user_id=alice.id)

    assert service.mes_conversations(user_id=alice.id)[0].non_lus == 0


def test_compter_non_lus_additionne_toutes_les_conversations(
    db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    deuxieme_item = Item(
        titre="Perceuse", tarif_jour=2, disponible=True, owner_id=alice.id
    )
    db.add(deuxieme_item)
    db.flush()
    service = _service(db)
    service.envoyer_message(item_id=item_velo.id, auteur_id=bob.id, contenu="Bonjour")
    service.envoyer_message(item_id=deuxieme_item.id, auteur_id=bob.id, contenu="Salut")

    assert service.compter_non_lus(user_id=alice.id) == 2
