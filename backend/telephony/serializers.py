from rest_framework import serializers

from .models import AgentSession, Call, CallEvent, Conversation, PhoneNumber


class PhoneNumberSerializer(serializers.ModelSerializer):
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)

    class Meta:
        model = PhoneNumber
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "branch",
            "branch_name",
            "did_number",
            "label",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class ConversationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Conversation
        fields = ["id", "transcript", "current_state", "summary", "created_at", "updated_at"]


class CallSerializer(serializers.ModelSerializer):
    conversation = ConversationSerializer(read_only=True)
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)

    class Meta:
        model = Call
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "branch",
            "phone_number",
            "caller_number",
            "called_did",
            "asterisk_channel_id",
            "status",
            "started_at",
            "ended_at",
            "duration_seconds",
            "recording_url",
            "conversation",
        ]
        read_only_fields = ["id", "started_at"]


class AgentSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentSession
        fields = ["id", "hospital", "call", "state_data", "is_active", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class CallEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = CallEvent
        fields = ["id", "call", "event_type", "payload", "created_at"]
        read_only_fields = ["id", "created_at"]
