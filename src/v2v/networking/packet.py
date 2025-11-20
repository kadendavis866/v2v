class Packet:
    def __init__(self, sender_uuid, receiver_uuid, message):
        self.sender_uuid = sender_uuid
        self.receiver_uuid = receiver_uuid
        self.message = message