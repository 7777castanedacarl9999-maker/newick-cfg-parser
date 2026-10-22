import itertools

def generate_tokens(length=8):
    tokens = ['(', ')', ',', ':', ';', 'ID', 'NUM']
    for i in range(1, length + 1):
        for combo in itertools.product(tokens, repeat=i):
            yield " ".join(combo)

if __name__ == "__main__":
    count = 0
    with open("../data/generated_tokens.txt", "w") as f:
        for string in generate_tokens(4): # Limited length for sample script
            f.write(string + "\n")
            count += 1
    print(f"Generated {count} token strings.")
