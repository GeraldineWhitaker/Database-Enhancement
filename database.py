# Geraldine Whitaker
# This file defines the MongoDBHandler class,
# manages the connection to MongoDB,
# converts Dog and Monkey objects to and from database documents
# and performs CRUD operations

from pymongo import MongoClient, ASCENDING
from typing import List

from Dog import Dog
from Monkey import Monkey
from RescueAnimal import RescueAnimal


class MongoDBHandler:
    # Connect to MongoDB and initialize collections
    def __init__(self, db_name: str = "grazioso", uri: str = "mongodb://localhost:27017/"):
        self.client = MongoClient(uri)
        self.db = self.client[db_name]
        self.dogs = self.db["dogs"]
        self.monkeys = self.db["monkeys"]

        # Create indexes that enforce unique names and are case-insensitive
        self.dogs.create_index([("name_lc", ASCENDING)], unique=True)
        self.monkeys.create_index([("name_lc", ASCENDING)], unique=True)

    # Allows safe comparisons
    @staticmethod
    def _lc(s: str) -> str:
        return (s or "").strip().lower()

    # Converts Object to MongoDB
    def dog_to_doc(self, dog: Dog) -> dict:
        return {
            "name": dog.name,
            "name_lc": self._lc(dog.name),
            "breed": dog.breed,
            "gender": dog.gender,
            "age": dog.age,
            "weight": dog.weight,
            "acquisition_date": dog.acquisition_date,
            "acquisition_country": dog.acquisition_country,
            "training_status": dog.training_status,
            "reserved": dog.reserved,
            "in_service_country": dog.in_service_country,
        }

    # Converts Object to MongoDB document
    def monkey_to_doc(self, monkey: Monkey) -> dict:
        return {
            "name": monkey.name,
            "name_lc": self._lc(monkey.name),
            "species": monkey.species,
            "gender": monkey.gender,
            "age": monkey.age,
            "weight": monkey.weight,
            "acquisition_date": monkey.acquisition_date,
            "acquisition_country": monkey.acquisition_country,
            "training_status": monkey.training_status,
            "reserved": monkey.reserved,
            "in_service_country": monkey.in_service_country,
            "tail_length": monkey.tail_length,
            "height": monkey.height,
            "body_length": monkey.body_length,
        }

    # Converts MongoDB document to Object
    def doc_to_dog(self, doc: dict) -> Dog:
        return Dog(
            doc.get("name", ""),
            doc.get("breed", ""),
            doc.get("gender", ""),
            int(doc.get("age", 0)),
            float(doc.get("weight", 0)),
            doc.get("acquisition_date", ""),
            doc.get("acquisition_country", ""),
            doc.get("training_status", ""),
            bool(doc.get("reserved", False)),
            doc.get("in_service_country", ""),
        )

    # Converts MongoDB to Object
    def doc_to_monkey(self, doc: dict) -> Monkey:
        return Monkey(
            doc.get("name", ""),
            doc.get("species", ""),
            doc.get("gender", ""),
            int(doc.get("age", 0)),
            float(doc.get("weight", 0)),
            doc.get("acquisition_date", ""),
            doc.get("acquisition_country", ""),
            doc.get("training_status", ""),
            bool(doc.get("reserved", False)),
            doc.get("in_service_country", ""),
            float(doc.get("tail_length", 0)),
            float(doc.get("height", 0)),
            float(doc.get("body_length", 0)),
        )

    # Check if name exists to avoid duplicates
    def name_exists_anywhere(self, name: str) -> bool:
        key = self._lc(name)
        if not key:
            return False
        return (self.dogs.find_one({"name_lc": key}) is not None) or (self.monkeys.find_one({"name_lc": key}) is not None)

    #  CRUD: Create
    def add_animal(self, animal):

        if self.name_exists_anywhere(animal.name):
            return False

        if isinstance(animal, Dog):
            self.dogs.insert_one(self.dog_to_doc(animal))
            return True

        if isinstance(animal, Monkey):
            self.monkeys.insert_one(self.monkey_to_doc(animal))
            return True

        raise ValueError("Unsupported animal type.")

    def get_all_dogs(self) -> List[Dog]:
        docs = list(self.dogs.find({}).sort("name_lc", 1))
        return [self.doc_to_dog(d) for d in docs]

    #  CRUD: Read
    def get_all_monkeys(self) -> List[Monkey]:
        docs = list(self.monkeys.find({}).sort("name_lc", 1))
        return [self.doc_to_monkey(d) for d in docs]

    def get_all_animals(self) -> List[RescueAnimal]:
        return self.get_all_dogs() + self.get_all_monkeys()

    def get_unreserved_animals(self) -> List[RescueAnimal]:
        dogs = [self.doc_to_dog(d) for d in self.dogs.find({"reserved": False}).sort("name_lc", 1)]
        monkeys = [self.doc_to_monkey(m) for m in self.monkeys.find({"reserved": False}).sort("name_lc", 1)]
        return dogs + monkeys

    #  CRUD: Update
    def update_reservation_by_name(self, name: str, reserved: bool) -> bool:
        key = self._lc(name)
        r1 = self.dogs.update_one({"name_lc": key}, {"$set": {"reserved": reserved}})
        if r1.matched_count:
            return True
        r2 = self.monkeys.update_one({"name_lc": key}, {"$set": {"reserved": reserved}})
        return bool(r2.matched_count)

    def update_training_status_by_name(self, name: str, training_status: str) -> bool:
        key = self._lc(name)
        r1 = self.dogs.update_one({"name_lc": key}, {"$set": {"training_status": training_status}})
        if r1.matched_count:
            return True
        r2 = self.monkeys.update_one({"name_lc": key}, {"$set": {"training_status": training_status}})
        return bool(r2.matched_count)
