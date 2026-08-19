from backend.app.ai.learning.alphabet_selector import AlphabetSelector


def main():

    selector = AlphabetSelector()

    print("\nAvailable Alphabets")
    print("-" * 50)

    print(selector.get_all_alphabets())

    selected = selector.select("A")

    print("\nSelected Alphabet")
    print("-" * 50)

    print(selected)

    print("\nCurrent Alphabet")
    print("-" * 50)

    print(selector.get_current())


if __name__ == "__main__":

    main()