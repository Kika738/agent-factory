from catalog_lib import arguments, generate

if __name__ == '__main__':
    args = arguments('Générer l’index du catalogue')
    print(generate(audience=args.audience))
