class AlphabetSelector:

    def __init__(self):

        self.alphabets = [

            chr(letter)

            for letter in range(

                ord("A"),

                ord("Z") + 1

            )

        ]

        self.current_alphabet = None

    # --------------------------------------------------

    def select(self, alphabet):

        alphabet = alphabet.upper()

        if alphabet not in self.alphabets:

            raise ValueError(

                f"Invalid alphabet: {alphabet}. "

                "Please select a letter from A-Z."

            )

        self.current_alphabet = alphabet

        return self.current_alphabet

    # --------------------------------------------------

    def get_current(self):

        return self.current_alphabet

    # --------------------------------------------------

    def get_all_alphabets(self):

        return self.alphabets.copy()