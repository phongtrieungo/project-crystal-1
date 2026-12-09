/* Godot 4.6.1 C GDExtension binding for the Project Crystal Phase 02 frontend.
   gdextension_interface.h is generated from the pinned Godot editor at build time. */
#include "gdextension_interface.h"

#include <stdint.h>

const char *crystal_frontend_dispatch_line(const char *line);
void crystal_frontend_destroy(void);

typedef union {
    uint64_t alignment;
    unsigned char data[8]; /* float_64 String and StringName from extension_api.json */
} GodotString;

static GDExtensionInterfaceStringNameNewWithUtf8Chars new_name;
static GDExtensionInterfaceStringNewWithUtf8Chars new_string;
static GDExtensionInterfaceStringToUtf8Chars string_to_utf8;
static GDExtensionInterfaceVariantGetType variant_type;
static GDExtensionInterfaceClassdbRegisterExtensionClass4 register_class;
static GDExtensionInterfaceClassdbRegisterExtensionClassMethod register_method;
static GDExtensionInterfaceClassdbUnregisterExtensionClass unregister_class;
static GDExtensionVariantFromTypeConstructorFunc from_string;
static GDExtensionTypeFromVariantConstructorFunc to_string;
static GDExtensionPtrDestructor destroy_name;
static GDExtensionPtrDestructor destroy_string;

static void dispatch_line(void *userdata, GDExtensionClassInstancePtr instance,
                          const GDExtensionConstVariantPtr *args, GDExtensionInt count,
                          GDExtensionVariantPtr result, GDExtensionCallError *error)
{
    (void)userdata;
    (void)instance;
    if (count != 1 || variant_type(args[0]) != GDEXTENSION_VARIANT_TYPE_STRING) {
        error->error = count == 0 ? GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS :
                       count > 1 ? GDEXTENSION_CALL_ERROR_TOO_MANY_ARGUMENTS :
                                   GDEXTENSION_CALL_ERROR_INVALID_ARGUMENT;
        error->argument = 0;
        error->expected = GDEXTENSION_VARIANT_TYPE_STRING;
        return;
    }

    GodotString input;
    to_string(&input, (GDExtensionVariantPtr)args[0]);
    char buffer[512];
    GDExtensionInt written = string_to_utf8(&input, buffer, (GDExtensionInt)(sizeof(buffer) - 1));
    if (written < 0) {
        written = 0;
    } else if (written >= (GDExtensionInt)sizeof(buffer)) {
        written = (GDExtensionInt)(sizeof(buffer) - 1);
    }
    buffer[written] = '\0';
    destroy_string(&input);

    GodotString reply;
    new_string(&reply, crystal_frontend_dispatch_line(buffer));
    from_string(result, &reply);
    destroy_string(&reply);
    error->error = GDEXTENSION_CALL_OK;
}

static void initialize(void *library, GDExtensionInitializationLevel level)
{
    if (level != GDEXTENSION_INITIALIZATION_SCENE) {
        return;
    }
    GodotString type, parent, name, argument, empty, hint;
    new_name(&type, "CrystalFrontendBridge");
    new_name(&parent, "Object");
    new_name(&name, "dispatch_line");
    new_name(&argument, "line");
    new_name(&empty, "");
    new_string(&hint, "");

    const GDExtensionClassCreationInfo4 cls = {.is_abstract = 1, .is_exposed = 1};
    register_class(library, &type, &parent, &cls);

    GDExtensionPropertyInfo result = {
        .type = GDEXTENSION_VARIANT_TYPE_STRING,
        .name = &empty, .class_name = &empty, .hint_string = &hint
    };
    GDExtensionPropertyInfo parameter = {
        .type = GDEXTENSION_VARIANT_TYPE_STRING,
        .name = &argument, .class_name = &empty, .hint_string = &hint
    };
    GDExtensionClassMethodArgumentMetadata metadata = GDEXTENSION_METHOD_ARGUMENT_METADATA_NONE;
    const GDExtensionClassMethodInfo method = {
        .name = &name, .call_func = dispatch_line,
        .method_flags = GDEXTENSION_METHOD_FLAG_STATIC, .has_return_value = 1,
        .return_value_info = &result, .argument_count = 1,
        .arguments_info = &parameter, .arguments_metadata = &metadata
    };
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
        new_name(&type, "CrystalFrontendBridge");
        unregister_class(library, &type);
        destroy_name(&type);
        crystal_frontend_destroy();
    }
}

GDExtensionBool crystal_frontend_init(GDExtensionInterfaceGetProcAddress get,
                                      GDExtensionClassLibraryPtr library,
                                      GDExtensionInitialization *init)
{
    new_name = (GDExtensionInterfaceStringNameNewWithUtf8Chars)get("string_name_new_with_utf8_chars");
    new_string = (GDExtensionInterfaceStringNewWithUtf8Chars)get("string_new_with_utf8_chars");
    string_to_utf8 = (GDExtensionInterfaceStringToUtf8Chars)get("string_to_utf8_chars");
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
    to_string = to(GDEXTENSION_VARIANT_TYPE_STRING);
    destroy_name = destructor(GDEXTENSION_VARIANT_TYPE_STRING_NAME);
    destroy_string = destructor(GDEXTENSION_VARIANT_TYPE_STRING);
    *init = (GDExtensionInitialization){
        GDEXTENSION_INITIALIZATION_SCENE, library, initialize, deinitialize
    };
    return 1;
}
