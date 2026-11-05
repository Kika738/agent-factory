from catalog_lib import arguments, build

if __name__ == '__main__':
    args = arguments('Construire le site statique')
    print(build(audience=args.audience))
