/* Godot 4.6.1 C interface, generated from the pinned editor at build time. */
#include "gdextension_interface.h"

#include <stdint.h>

const char *probe_exchange(int intent);
void probe_destroy(void);

typedef union {
    uint64_t alignment;
    unsigned char data[8]; /* float_64 String and StringName from extension_api.json */
} GodotString;

static GDExtensionInterfaceStringNameNewWithUtf8Chars new_name;
static GDExtensionInterfaceStringNewWithUtf8Chars new_string;
static GDExtensionInterfaceVariantGetType variant_type;
static GDExtensionInterfaceClassdbRegisterExtensionClass4 register_class;
static GDExtensionInterfaceClassdbRegisterExtensionClassMethod register_method;
static GDExtensionInterfaceClassdbUnregisterExtensionClass unregister_class;
static GDExtensionVariantFromTypeConstructorFunc from_string;
static GDExtensionTypeFromVariantConstructorFunc to_int;
static GDExtensionPtrDestructor destroy_name;
static GDExtensionPtrDestructor destroy_string;

static void exchange(void *userdata, GDExtensionClassInstancePtr instance,
                     const GDExtensionConstVariantPtr *args, GDExtensionInt count,
                     GDExtensionVariantPtr result, GDExtensionCallError *error)
{
    (void)userdata;
    (void)instance;
    if (count != 1 || variant_type(args[0]) != GDEXTENSION_VARIANT_TYPE_INT) {
        error->error = count == 0 ? GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS :
                       count > 1 ? GDEXTENSION_CALL_ERROR_TOO_MANY_ARGUMENTS :
                                   GDEXTENSION_CALL_ERROR_INVALID_ARGUMENT;
        error->argument = 0;
        error->expected = GDEXTENSION_VARIANT_TYPE_INT;
        return;
    }
    int64_t intent;
    to_int(&intent, (GDExtensionVariantPtr)args[0]);
    GodotString json;
    new_string(&json, probe_exchange(intent >= 0 && intent <= 5 ? (int)intent : -1));
    from_string(result, &json);
    destroy_string(&json);
    error->error = GDEXTENSION_CALL_OK;
}

static void initialize(void *library, GDExtensionInitializationLevel level)
{
    if (level != GDEXTENSION_INITIALIZATION_SCENE) {
        return;
    }
    GodotString type, parent, name, argument, empty, hint;
    new_name(&type, "CrystalProbe");
    new_name(&parent, "Object");
    new_name(&name, "exchange");
    new_name(&argument, "intent");
    new_name(&empty, "");
    new_string(&hint, "");
    const GDExtensionClassCreationInfo4 cls = {.is_abstract = 1, .is_exposed = 1};
    register_class(library, &type, &parent, &cls);
    GDExtensionPropertyInfo result = {.type = GDEXTENSION_VARIANT_TYPE_STRING,
        .name = &empty, .class_name = &empty, .hint_string = &hint};
    GDExtensionPropertyInfo parameter = {.type = GDEXTENSION_VARIANT_TYPE_INT,
        .name = &argument, .class_name = &empty, .hint_string = &hint};
    GDExtensionClassMethodArgumentMetadata metadata = GDEXTENSION_METHOD_ARGUMENT_METADATA_INT_IS_INT64;
    const GDExtensionClassMethodInfo method = {.name = &name, .call_func = exchange,
        .method_flags = GDEXTENSION_METHOD_FLAG_STATIC, .has_return_value = 1,
        .return_value_info = &result, .argument_count = 1, .arguments_info = &parameter,
        .arguments_metadata = &metadata};
    register_method(library, &type, &method);
    destroy_string(&hint);
    destroy_name(&empty);
    destroy_name(&argument);
    destroy_name(&name);
    destroy_name(&parent);
    destroy_name(&type);
}

static void deinitialize(void *library, GDExtensionInitializationLevel level)
{
    if (level == GDEXTENSION_INITIALIZATION_SCENE) {
        GodotString type;
        new_name(&type, "CrystalProbe");
        unregister_class(library, &type);
        destroy_name(&type);
        probe_destroy();
    }
}

GDExtensionBool crystal_probe_init(GDExtensionInterfaceGetProcAddress get,
                                  GDExtensionClassLibraryPtr library,
                                  GDExtensionInitialization *init)
{
    new_name = (GDExtensionInterfaceStringNameNewWithUtf8Chars)get("string_name_new_with_utf8_chars");
    new_string = (GDExtensionInterfaceStringNewWithUtf8Chars)get("string_new_with_utf8_chars");
    variant_type = (GDExtensionInterfaceVariantGetType)get("variant_get_type");
    register_class = (GDExtensionInterfaceClassdbRegisterExtensionClass4)get("classdb_register_extension_class4");
    register_method = (GDExtensionInterfaceClassdbRegisterExtensionClassMethod)get("classdb_register_extension_class_method");
    unregister_class = (GDExtensionInterfaceClassdbUnregisterExtensionClass)get("classdb_unregister_extension_class");
    GDExtensionInterfaceGetVariantFromTypeConstructor from =
        (GDExtensionInterfaceGetVariantFromTypeConstructor)get("get_variant_from_type_constructor");
    GDExtensionInterfaceGetVariantToTypeConstructor to =
        (GDExtensionInterfaceGetVariantToTypeConstructor)get("get_variant_to_type_constructor");
    GDExtensionInterfaceVariantGetPtrDestructor destructor =
        (GDExtensionInterfaceVariantGetPtrDestructor)get("variant_get_ptr_destructor");
    from_string = from(GDEXTENSION_VARIANT_TYPE_STRING);
    to_int = to(GDEXTENSION_VARIANT_TYPE_INT);
    destroy_name = destructor(GDEXTENSION_VARIANT_TYPE_STRING_NAME);
    destroy_string = destructor(GDEXTENSION_VARIANT_TYPE_STRING);
    *init = (GDExtensionInitialization){GDEXTENSION_INITIALIZATION_SCENE, library, initialize, deinitialize};
    return 1;
}
