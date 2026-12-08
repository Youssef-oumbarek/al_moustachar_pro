from unittest.mock import MagicMock

from backend.auth import TokenData
from backend.routes import chat


def test_conversation_scope(monkeypatch):
    collection = MagicMock()
    collection.find.return_value = []
    adapter = MagicMock()
    adapter.return_value.get_collection.return_value = collection
    monkeypatch.setattr(chat, "AstraDBAdapter", adapter)
    monkeypatch.setattr(chat, "detect_intent", lambda _: "legal_question")
    agent = MagicMock(return_value={"answer": None})
    monkeypatch.setattr(chat, "execute_rag_legal_agent", agent)
    request = chat.ChatRequest(question="Question juridique", session_id="conversation")
    sessions = []
    for owner in ("a", "a", "b", "anonymous"):
        collection.find.reset_mock()
        response = chat.handle_chat_message(request, TokenData(user_id=owner, email="test@example.org"))
        assert response.session_id == request.session_id
        if owner == "anonymous":
            collection.find.assert_not_called()
        else:
            collection.find.assert_called_once_with(
                {"session_id": request.session_id, "user_id": owner}, limit=3
            )
        sessions.append(agent.call_args.args[0].session_id)
    assert sessions[0] == sessions[1]
    assert len(set(sessions)) == 3
