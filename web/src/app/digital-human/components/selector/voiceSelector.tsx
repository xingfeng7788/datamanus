'use client'

import { memo } from 'react';
import {
    Autocomplete,
    AutocompleteItem
} from "../ui-stub";

const VoiceSelector = memo(({
    name,
    description,
    required,
    choices,
    default: defaultValue
}: {
    name: string,
    description: string,
    required: boolean,
    choices: string[],
    default: string
}) => {
    return (
        <Autocomplete
            className="max-w-md"
            isReadOnly={true}
            name={name}
            label={name}
            key={name}
            required={required}
            placeholder={description}
            defaultSelectedKeys={[defaultValue]}
        >
            {
                choices.map((choice) => (
                    <AutocompleteItem key={choice as string}>{choice}</AutocompleteItem>
                ))
            }
        </Autocomplete>
    )
});

export default VoiceSelector;